"""A scripted stand-in for the game server, for looking at the play screen before the real server exists.

It serves web/, /art/ and /content/ like the real server and answers the routes of docs/contracts.md with a
scripted scene built from the real Thimblewick zone file: a lobby, Begin, the opening lines, walking (Nib and
Gorp notice a hero who comes near, and a fight starts), attacks with rolls, hits, drops and bursts, End turn and
"I pass", the kobolds' turns by code, refusals with reasons, the old well down to the Underburrow and its
arrival cutscene. Typing "attack" or "fight" near the kobolds starts the fight too; "bush" or "dragon" is refused.

    uv run python tools/mockserver.py [port]      (default 8830; open http://localhost:8830/?mute=1&name=Roman)
"""

import http.server
import json
import mimetypes
import queue
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.mock import actions, story  # noqa: E402
from tools.mock.table import Table  # noqa: E402

FOLDERS = {"/art/": ROOT / "art", "/content/": ROOT / "content", "/music/": ROOT / "music"}
PING_S = 5.0
TALK_TEXT = "I tiptoe up behind Nib and try to snatch a pie."

TABLE = Table(ROOT)


def locked(handler):
    def run(client: str, body: dict):
        with TABLE.lock:
            return handler(TABLE, client, body)

    return run


POSTS = {
    "name": locked(story.name),
    "claim": locked(story.claim),
    "unclaim": locked(story.unclaim),
    "begin": locked(story.begin),
    "new": locked(story.new),
    "say": locked(story.say),
    "walk": locked(actions.walk),
    "attack": locked(actions.attack),
    "end_turn": locked(actions.end_turn),
    "travel": locked(lambda t, c, b: actions.travel(t, c, b, lambda zone: story.arrived(t, zone))),
}


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_args):
        pass

    def client(self) -> str | None:
        query = parse_qs(urlparse(self.path).query)
        return self.headers.get("X-Client") or query.get("client", [None])[0]

    def send_json(self, status: int, data) -> None:
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    # ---- GET
    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/events", "/api/me") and not self.client():
            return self.send_json(400, {"error": "Who are you? Send X-Client (or ?client=)."})
        if path == "/events":
            return self.stream()
        if path == "/api/me":
            player = TABLE.player(self.client())
            return self.send_json(200, {"id": player["id"], "name": player["name"]})
        if path == "/api/state":
            with TABLE.lock:
                return self.send_json(200, TABLE.snapshot())
        if path.startswith("/audio/"):
            return self.send_json(404, {"error": "The mock has no voices."})
        self.serve_file(path)

    def file_for(self, path: str) -> Path:
        for prefix, folder in FOLDERS.items():
            if path.startswith(prefix):
                return folder / path[len(prefix) :]
        return ROOT / "web" / (path.lstrip("/") or "index.html")

    def serve_file(self, path: str) -> None:
        file = self.file_for(path)
        if file.is_dir():
            file = file / "index.html"
        if ".." in path or not file.is_file():
            return self.send_json(404, {"error": "Not found."})
        data = file.read_bytes()
        kind = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
        if file.suffix in (".js", ".mjs"):
            kind = "text/javascript"
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def stream(self) -> None:
        client = self.client()
        inbox, hello = TABLE.subscribe(client)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.send_event("hello", hello)
            self.pump(inbox)
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            pass
        finally:
            TABLE.unsubscribe(client, inbox)

    def pump(self, inbox: queue.Queue) -> None:
        while True:
            try:
                beat = inbox.get(timeout=PING_S)
            except queue.Empty:
                self.wfile.write(b": ping\n\n")
                self.wfile.flush()
                continue
            self.send_event("beat", beat)

    def send_event(self, name: str, data) -> None:
        self.wfile.write(f"event: {name}\ndata: {json.dumps(data)}\n\n".encode())
        self.wfile.flush()

    # ---- POST
    def do_POST(self):
        route = urlparse(self.path).path.removeprefix("/api/")
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        client = self.client()
        if not client:
            return self.send_json(403, {"error": "Who are you? Send X-Client."})
        TABLE.player(client)
        if route == "talk":
            return self.send_json(200, {"text": TALK_TEXT})
        if route == "heard":
            TABLE.heard(client, int(json.loads(raw or b"{}").get("seq", -1)))
            return self.send_json(200, {"ok": True, "v": TABLE.v})
        if route not in POSTS:
            return self.send_json(404, {"error": "No such route."})
        try:
            body = json.loads(raw or b"{}")
        except json.JSONDecodeError:
            return self.send_json(400, {"error": "The body is not JSON."})
        status, answer = POSTS[route](client, body)
        self.send_json(status, answer)


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8830
    print(f"mock game server on http://localhost:{port}")
    Server(("127.0.0.1", port), Handler).serve_forever()
