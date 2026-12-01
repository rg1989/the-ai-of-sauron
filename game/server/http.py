"""The HTTP server (docs/contracts.md section 4): routes to a table object given at start, the event stream, the
audio files, static files. Stdlib ThreadingHTTPServer, HTTP/1.1, one daemon thread per connection.

Every request is identified (game/table/identity.py). On the hub an outsider gets 403 on every route; nobody (no player
id) gets 403 on /api and /events. Only the host reaches the settings object (SPEC 5b); anyone else reads {"host":
false}. Only the host reads the usage object (GET /api/usage, SPEC 5b "Usage"); anyone else gets 403. Replies are
{"ok": true, ...} or {"error": reason} with the refusal's status; an exception (an OSError of the game too) is a 500
with a logged traceback. A failure of the connection itself is files.Gone: the connection is
dropped. A reply to a request whose body was not read closes the connection, so the body is never parsed as the next
request (an outsider must not smuggle a request in it).
"""

import json
import logging
import queue
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Protocol
from urllib.parse import parse_qs, urlsplit

from game.config import Config
from game.server import files, sse
from game.server.bodies import has_body, json_object
from game.table.errors import BAD_INPUT, NOT_HOST, NOT_YOURS, Refused
from game.table.identity import NO_ID, Player, identify, outsider
from game.table.invite import Address

log = logging.getLogger("game.server")

BODY_CAP = 25_000_000
AUDIO_WAIT = 40  # seconds a voice line's file may take to be ready
_PLAY = (
    "say walk attack travel pick_up steal gear rest hit_die level prepare end_turn heard difficulty style sneak pause"
)
_MATURE = "heat"  # a mature act's level, the host's (game/table/heat.py)
_SAVES = "save saves load hero_name"  # saves per character and a hero's own name (game/table/saving.py, slots.py)
COMMANDS = frozenset(
    f"name claim unclaim begin new menu {_PLAY} {_MATURE} {_SAVES}".split()
)  # POST /api/<kind> with a JSON object body
SETTINGS = "/api/settings"  # GET: the view; POST: a change (the settings object's view / change)
SETTINGS_TEST = "/api/settings_test"  # POST {"what", "id"}: the settings object's test
USAGE = "/api/usage"  # GET: the usage object's view, the host's only (SPEC 5b "Usage")
WATCH = "/api/watch"  # GET ?id=<figure>: what a figure watches (docs/sight-and-sneak.md section 4)
AUDIO = re.compile(r"^/audio/([A-Za-z0-9_-]{1,80})/(\d{1,9}(?:-\d{1,2})?)\.wav$")  # a line, or a clip of it
AUDIO_EXT = re.compile(r"^(webm|ogg|wav|mp4|m4a|mp3)$")
TIMEOUT = 30.0  # seconds a connection may stay silent
TRIPPED = "The game tripped. Try again."
NOT_FOUND = "There is nothing here."


class Table(Protocol):
    """What the server needs from the table (game/table/table.py). Optional: listening(address), told once bound
    where the server listens (game/table/invite.py Address: the lobby's invite)."""

    def hello(self, player: Player) -> dict: ...  # {"me", "state", "log"}

    def state(self, player: Player) -> dict: ...

    def is_host(self, player: Player) -> bool: ...  # may this player read and change the settings

    def subscribe(self, player: Player) -> queue.Queue: ...  # counts the screen as open (clients.opened)

    def unsubscribe(self, player: Player, q: queue.Queue) -> None: ...  # and closed

    def command(self, player: Player, kind: str, args: dict) -> dict: ...  # may raise Refused

    def watch(self, player: Player, figure: str) -> dict: ...  # a read; may raise Refused

    def audio(self, rel: str, timeout: float) -> bytes | None: ...  # rel: "<game>/<seq>.wav"

    def transcribe(self, player: Player, seat: int, audio: bytes, ext: str) -> str: ...


class Settings(Protocol):
    """The settings object (game/settings_api.py SettingsApi): each may raise Refused."""

    def view(self, player: Player) -> dict: ...

    def change(self, player: Player, args: dict) -> dict: ...  # answers the new view

    def test(self, player: Player, args: dict) -> dict: ...  # {"ok": true, "seconds"} | {"ok": false, "why"}


def serve(
    table: Table, config: Config, ping=sse.PING, timeout=TIMEOUT, settings: Settings | None = None, usage=None
) -> ThreadingHTTPServer:
    """The server, bound and ready; the caller runs serve_forever(). Port 0 picks a free port. `timeout`: seconds
    a connection may sit silent (an idle keep-alive, a body that stops coming) before it is dropped. `settings`:
    the settings object (None: the host reads {"host": true} and every change is refused). `usage`: the usage object,
    game/usage/view.py UsageView: view() -> dict (None: GET /api/usage is 404)."""
    attrs = {"table": table, "config": config, "ping": ping, "timeout": timeout, "settings": settings, "usage": usage}
    handler = type("BoundHandler", (Handler,), attrs)
    server = _Server((config.host, config.port), handler)
    server.daemon_threads = True
    _tell_where(table, config, server.server_address[1])
    return server


def _tell_where(table: Table, config: Config, port: int) -> None:
    """The table learns where it listens (the invite: DM_HOST, the port bound, DM_PUBLIC_URL, behind the hub)."""
    listening = getattr(table, "listening", None)
    if listening is not None:
        listening(Address(config.host, port, config.public_url, bool(config.gate_key)))


class _Server(ThreadingHTTPServer):
    """A page asks for many files at once: the default waiting line of 5 connections refuses some of them."""

    request_queue_size = 128


class Handler(BaseHTTPRequestHandler):
    """One connection. Per request: `unread` while the request carries a body not read yet (a reply then closes
    the connection, so that body is never parsed as a request); `began` once the status line is written."""

    protocol_version = "HTTP/1.1"
    table: Table
    config: Config
    ping: float
    settings: Settings | None
    usage: object
    began = False
    unread = False

    def do_GET(self):
        self._guarded(self._get)

    def do_POST(self):
        self._guarded(self._post)

    def do_HEAD(self):
        self._guarded(self._head)

    def log_message(self, fmt, *args):
        log.debug(fmt, *args)

    def _guarded(self, route) -> None:
        self.began = False
        self.unread = has_body(self.headers)
        try:
            self._route(urlsplit(self.path), route)
        except files.Gone:
            self.close_connection = True  # the screen went away, or the socket timed out

    def _route(self, url, route) -> None:
        player = self._player(url)
        try:
            if outsider(player.id, self.config.gate_key):
                return self._outsider(url.path)
            if not player.id and _needs_id(url.path):
                raise Refused(NOT_YOURS, NO_ID)
            route(url, player)
        except Refused as refused:
            self._json({"error": refused.reason}, refused.status)
        except files.Gone:
            raise
        except Exception:
            self._tripped(url.path)

    def _tripped(self, path: str) -> None:
        """An error of the game (an OSError of a save or a network call too): logged, and a 500 when no reply began."""
        log.exception("%s %s failed", self.command, path)
        if self.began:
            self.close_connection = True  # half a reply (or a stream) was written: nothing more can follow
            return
        self._json({"error": TRIPPED}, 500)

    def _player(self, url) -> Player:
        client = self.headers.get("X-Client") or _query(url, "client")
        return identify(self.headers, client, self.config.gate_key)

    def _outsider(self, path: str) -> None:
        hub = self.config.public_url or "the games hub"
        why = f"Open this game from {hub}."
        if _needs_id(path):
            return self._json({"error": why}, 403)
        self._send(403, why.encode(), "text/plain; charset=utf-8")

    def _get(self, url, player: Player) -> None:
        path = url.path
        if path == "/events":
            return sse.stream(self, self.table, player, self.ping)
        if path == "/api/me":
            return self._json(self.table.hello(player)["me"])
        if path == "/api/state":
            return self._json(self.table.state(player))
        if path == SETTINGS:
            return self._json(self._settings_view(player))
        if path == USAGE:
            return self._json(self._usage_view(player))
        if path == WATCH:
            return self._json(self.table.watch(player, _query(url, "id")))
        if path.startswith("/api/"):
            raise Refused(404, NOT_FOUND)
        if path.startswith("/audio/"):
            return self._audio(path)
        self._file(path)

    def _head(self, url, _player: Player) -> None:
        """HEAD of a file (the page, art, music, content): its headers. The API, events and audio: 405."""
        if _needs_id(url.path) or url.path.startswith("/audio/"):
            raise Refused(405, "Only GET or POST here.")
        self._file(url.path)

    def _file(self, path: str) -> None:
        hit = files.resolve(self.config, path)
        if hit is None:
            return self._send(404, b"not found", "text/plain")
        files.send(self, hit)

    def _post(self, url, player: Player) -> None:
        raw = self._body()
        if url.path == "/api/talk":
            return self._talk(url, player, raw)
        if url.path in (SETTINGS, SETTINGS_TEST):
            return self._settings_post(url.path, player, json_object(raw))
        kind = url.path.removeprefix("/api/")
        if not url.path.startswith("/api/") or kind not in COMMANDS:
            raise Refused(404, NOT_FOUND)
        result = self.table.command(player, kind, json_object(raw)) or {}
        self._json({"ok": True, **result})

    def _settings_view(self, player: Player) -> dict:
        if not self.table.is_host(player):
            return {"host": False}
        if self.settings is None:
            return {"host": True}
        return self.settings.view(player)

    def _usage_view(self, player: Player) -> dict:
        if self.usage is None:
            raise Refused(404, NOT_FOUND)
        if not self.table.is_host(player):
            raise Refused(NOT_YOURS, NOT_HOST)
        return self.usage.view()

    def _settings_post(self, path: str, player: Player, args: dict) -> None:
        """A change answers {"ok": true, ...the new view}; a test answers the object's own reply."""
        if self.settings is None:
            raise Refused(404, NOT_FOUND)
        if not self.table.is_host(player):
            raise Refused(NOT_YOURS, NOT_HOST)
        if path == SETTINGS:
            return self._json({"ok": True, **self.settings.change(player, args)})
        self._json(self.settings.test(player, args))

    def _talk(self, url, player: Player, raw: bytes) -> None:
        """Raw audio for a seat (?seat=N&ext=webm): the words come back for the draft box."""
        seat = _query(url, "seat")
        ext = _query(url, "ext") or "webm"
        if not seat.isdigit():
            raise Refused(BAD_INPUT, "Which hero is speaking? The seat is missing.")
        if not AUDIO_EXT.match(ext):
            raise Refused(BAD_INPUT, "That kind of recording is not known.")
        text = self.table.transcribe(player, int(seat), raw, ext)
        self._json({"ok": True, "text": text})

    def _audio(self, path: str) -> None:
        match = AUDIO.match(path)
        body = self.table.audio(f"{match[1]}/{match[2]}.wav", AUDIO_WAIT) if match else None
        if body is None:
            return self._send(404, b"not found", "text/plain")
        self._send(200, body, "audio/wav")  # no-store: a new game may reuse the URL

    def _body(self) -> bytes:
        """The whole body. Refused before it is read, the reply closes the connection (`unread` stays)."""
        if "Transfer-Encoding" in self.headers:
            raise Refused(BAD_INPUT, "The request must say its length.")
        try:
            size = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            raise Refused(BAD_INPUT, "The request has a bad length.") from None
        if size > BODY_CAP or size < 0:
            raise Refused(413, "That is too big to send.")
        raw = self._read(size)
        self.unread = False
        return raw

    def _read(self, size: int) -> bytes:
        try:
            raw = self.rfile.read(size) if size else b""
        except OSError:
            raise files.Gone from None  # a timeout or a reset
        if len(raw) < size:
            raise files.Gone  # the screen closed before the whole body came
        return raw

    def _json(self, obj, status: int = 200) -> None:
        self._send(status, json.dumps(obj).encode(), "application/json")

    def _send(self, status: int, body: bytes, ctype: str) -> None:
        headers = {"Content-Type": ctype, "Content-Length": str(len(body)), "Cache-Control": files.NO_STORE}
        files.begin(self, status, headers)
        if self.command != "HEAD":
            files.write(self, body)


def _needs_id(path: str) -> bool:
    return path.startswith("/api/") or path == "/events"


def _query(url, name: str) -> str:
    return parse_qs(url.query).get(name, [""])[0]
