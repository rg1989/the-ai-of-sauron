"""The event stream (GET /events): "event: hello" once, then "event: beat" per beat, ": ping" when quiet.

The stream subscribes before it asks for the hello, so no beat falls between the two; a beat the hello's state
already holds (seq <= state.seq) is not sent again (game/table/beats.py keeps seq rising across new games, so an
open stream never skips a new game's beats). None on the queue ends the stream. A screen that went away is found
within CHECK seconds (its end of the socket reads as closed) or at the next write, and unsubscribed: the seat's
10 s grace (game/table/clients.py) starts then, not at the next ping.
"""

import json
import queue
import select
import socket
import time
from http.server import BaseHTTPRequestHandler

from game.server.files import Gone, begin, write
from game.table.identity import Player

PING = 15.0  # seconds: well under Cloudflare's 100 s idle limit
CHECK = 1.0  # seconds between two looks at whether the screen closed its end


# This server's start: a screen that comes back to a server started since (a restart, new code) loads the page again,
# so it never runs the old page against the new server (owner, 2026-11-22: the old action bar under the new menu).
BUILD = str(int(time.time() * 1000))


def stream(handler: BaseHTTPRequestHandler, table, player: Player, ping: float = PING) -> None:
    """Serve one screen's stream until it goes away or the table ends it. `table` is the http.Table protocol.
    An error of the table before the stream began goes up to the router (a 500)."""
    q = table.subscribe(player)
    try:
        hello = {**table.hello(player), "build": BUILD}  # a screen of an older build reloads (web/js/play/session.js)
        _start(handler)
        _event(handler, "hello", hello)
        _pump(handler, q, _seen(hello), ping)
    except Gone:
        pass  # the screen went away: a broken pipe, a reset or a timeout
    finally:
        table.unsubscribe(player, q)


def _start(handler: BaseHTTPRequestHandler) -> None:
    handler.close_connection = True
    headers = {"Content-Type": "text/event-stream", "Cache-Control": "no-store", "X-Accel-Buffering": "no"}
    begin(handler, 200, headers)


def _pump(handler: BaseHTTPRequestHandler, q: queue.Queue, seen: int, ping: float) -> None:
    step = min(ping, CHECK)
    quiet = 0.0
    while True:
        try:
            beat = q.get(timeout=step)
        except queue.Empty:
            if _closed(handler):
                return
            quiet += step
            if quiet >= ping:
                write(handler, b": ping\n\n")
                quiet = 0.0
            continue
        if beat is None:
            return
        if _seq(beat) > seen:
            _event(handler, "beat", beat)
            quiet = 0.0


def _closed(handler: BaseHTTPRequestHandler) -> bool:
    """The screen closed its end. A stream's client never sends more, so a readable socket that reads nothing
    has reached its end."""
    sock = handler.connection
    try:
        readable, _, _ = select.select([sock], [], [], 0)
        return bool(readable) and sock.recv(1, socket.MSG_PEEK) == b""
    except OSError:
        return True


def _event(handler: BaseHTTPRequestHandler, name: str, data: dict) -> None:
    text = json.dumps(data, separators=(",", ":"))  # json escapes newlines: one data line per event
    write(handler, f"event: {name}\ndata: {text}\n\n".encode())


def _seen(hello: dict) -> int:
    state = hello.get("state") or {}
    return state.get("seq", 0) if isinstance(state, dict) else 0


def _seq(beat: dict) -> float:
    seq = beat.get("seq")
    return seq if isinstance(seq, int) else float("inf")
