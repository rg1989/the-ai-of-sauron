"""A fake table and the real HTTP server on a free port, driven over urllib."""

import json
import queue
import threading
import urllib.error
import urllib.request
from urllib.error import URLError

import pytest

from game.config import Config
from game.server.http import serve
from game.table.errors import Refused

TRIPS = {
    "bug": RuntimeError("a bug"),
    "disk": FileNotFoundError("saves/current.json"),
    "net": URLError("groq down"),
}  # args {"trip": <key>} make a command raise this


class FakeTable:
    """Records every call; answers like the real table would."""

    def __init__(self):
        self.calls: list[tuple] = []
        self.queues: list[queue.Queue] = []
        self.unsubscribed = threading.Event()
        self.early: list[dict] = []  # beats put on a queue the moment it subscribes
        self.seq = 5
        self.listened: list = []  # where serve() said the server listens

    def hello(self, player):
        self.calls.append(("hello", player))
        return {"me": {"id": player.id, "name": player.name}, "state": {"v": 1, "seq": self.seq}, "log": []}

    def state(self, player):
        self.calls.append(("state", player))
        return {"v": 1, "seq": self.seq}

    def is_host(self, player):
        return player.id == "host"

    def listening(self, address):
        self.listened.append(address)

    def subscribe(self, player):
        q: queue.Queue = queue.Queue()
        for beat in self.early:
            q.put(beat)
        self.queues.append(q)
        return q

    def unsubscribe(self, player, q):
        self.queues.remove(q)
        self.unsubscribed.set()

    def command(self, player, kind, args):
        self.calls.append(("command", player, kind, args))
        if kind == "say" and args.get("text") == "now":
            raise Refused(409, "The DM is thinking.")
        if args.get("trip") in TRIPS:
            raise TRIPS[args["trip"]]
        return {"v": 3}

    def watch(self, player, figure):
        self.calls.append(("watch", player, figure))
        if figure != "nib":
            raise Refused(404, "Not in sight.")
        return {"id": "nib", "sees": [[10, 23]], "sneak": [], "walks": [[9, 22]]}

    def audio(self, rel, timeout):
        self.calls.append(("audio", rel, timeout))
        return b"RIFF-wav" if rel == "g-1/12.wav" else None

    def transcribe(self, player, seat, audio, ext):
        self.calls.append(("transcribe", player, seat, audio, ext))
        if ext == "ogg":
            raise URLError("groq down")
        return "I open the door"

    def publish(self, beat: dict):
        for q in list(self.queues):
            q.put(beat)

    def players(self) -> list:
        return [call[1] for call in self.calls if call[0] in ("command", "hello", "state", "transcribe")]


def make_root(tmp_path) -> str:
    files = {
        "web/index.html": "<html>dm</html>",
        "content/catalog/figures.json": "{}",
        "content/worlds/dd/world.json": "{}",
    }
    for rel, text in files.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    return str(tmp_path)


class Running:
    def __init__(self, server, table: FakeTable):
        self.server = server
        self.table = table
        self.base = f"http://127.0.0.1:{server.server_address[1]}"

    def request(self, path: str, body=None, headers: dict | None = None, method: str | None = None):
        """(status, headers, bytes) of one request. A dict body is sent as JSON."""
        data = json.dumps(body).encode() if isinstance(body, dict | list) else body
        req = urllib.request.Request(self.base + path, data=data, headers=headers or {}, method=method)
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, resp.headers, resp.read()
        except urllib.error.HTTPError as err:
            return err.code, err.headers, err.read()

    def json(self, path: str, body=None, headers: dict | None = None):
        status, _, raw = self.request(path, body, headers)
        return status, json.loads(raw)

    def open_events(self, query: str = "", headers: dict | None = None):
        req = urllib.request.Request(self.base + "/events" + query, headers=headers or {})
        return urllib.request.urlopen(req, timeout=5)

    @staticmethod
    def next_event(resp) -> tuple[str, str]:
        """The next SSE frame as (event or comment, data)."""
        name, data = "", ""
        while True:
            line = resp.readline().decode()
            if line in ("\n", ""):
                return name, data
            if line.startswith(":"):
                name = line.strip()
            elif line.startswith("event: "):
                name = line[7:].strip()
            elif line.startswith("data: "):
                data = line[6:].strip()


def start(table: FakeTable, config: Config, ping: float = 0.2, timeout: float = 5.0, settings=None) -> Running:
    server = serve(table, config, ping=ping, timeout=timeout, settings=settings)
    threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True).start()
    return Running(server, table)


@pytest.fixture
def running(tmp_path):
    config = Config.from_env({"DM_PORT": "0"}, root=make_root(tmp_path))
    live = start(FakeTable(), config)
    yield live
    live.server.shutdown()
    live.server.server_close()


@pytest.fixture
def gated(tmp_path):
    config = Config.from_env({"DM_PORT": "0", "DM_GATE_KEY": "k3y"}, root=make_root(tmp_path))
    live = start(FakeTable(), config)
    yield live
    live.server.shutdown()
    live.server.server_close()


@pytest.fixture
def server_with(tmp_path):
    """Start a server with other ping or timeout seconds: server_with(ping=30.0)."""
    started: list[Running] = []

    def make(**options) -> Running:
        config = Config.from_env({"DM_PORT": "0"}, root=make_root(tmp_path))
        started.append(start(FakeTable(), config, **options))
        return started[-1]

    yield make
    for live in started:
        live.server.shutdown()
        live.server.server_close()
