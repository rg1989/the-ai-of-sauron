"""One player at a running table, over real HTTP and SSE, without a browser (docs/integration.md section 8).

    bot = Bot(port, guest=False)            the host (Host: localhost:<port>)
    bot = Bot(port, guest=True, client="guest-1")
                                            a guest (Host: guest.localhost:<port>, X-Client: guest-1)
    bot.start()                              opens /events in a thread and waits for the hello
    bot.new("runaway-bestiary", "multiplayer")   the host makes a game from the menu (or over a game: New Adventure)
    bot.name("Nina"); bot.claim("nina"); bot.begin(); bot.menu()
    bot.say(text); bot.walk([x, y]); bot.attack("nib"); bot.travel([x, y]); bot.end_turn()
    bot.wait_floor_open(timeout)            until the table's floor is open again (after the reply's v)
    Bot(port, pace=True)                    reports a line heard only after its "ms", as a screen playing it does

Every beat is kept in `bot.beats` (and given to `on_beat`), and reported played at once (POST /api/heard), as a
screen does after playing it. A command answers (status, body); a refusal is (409, {"error": ...}), never raised.
Stdlib only (urllib); it starts no server.
"""

import json
import threading
import time
import urllib.error
import urllib.request

STREAM_TIMEOUT = 60.0  # seconds without a byte (the server pings every 15 s)


class Bot:
    def __init__(self, port: int, guest: bool = False, client: str = "guest-1", on_beat=None, pace: bool = False):
        self.port = port
        self.base = f"http://127.0.0.1:{port}"
        self.headers = (
            {"Host": f"guest.localhost:{port}", "X-Client": client} if guest else {"Host": f"localhost:{port}"}
        )
        self.client = client if guest else "host"
        self.on_beat = on_beat
        self.pace = pace
        self.beats: list[dict] = []
        self.hello: dict | None = None
        self.state: dict | None = None
        self.last_v = 0
        self._ready = threading.Event()
        self._stopping = threading.Event()
        self._lock = threading.Lock()
        self._stream = None
        self._thread = threading.Thread(target=self._listen, name=f"bot-{self.client}", daemon=True)

    # --- the stream ------------------------------------------------------------------------------------------------

    def start(self, timeout: float = 10.0) -> "Bot":
        self._thread.start()
        if not self._ready.wait(timeout):
            raise TimeoutError("no hello from the server")
        return self

    def stop(self) -> None:
        self._stopping.set()
        stream = self._stream
        if stream is not None:
            try:
                stream.close()
            except OSError:
                pass

    def _listen(self) -> None:
        request = urllib.request.Request(f"{self.base}/events?client={self.client}", headers=self.headers)
        with urllib.request.urlopen(request, timeout=STREAM_TIMEOUT) as stream:
            self._stream = stream
            event = None
            for raw in stream:
                if self._stopping.is_set():
                    return
                line = raw.decode("utf-8").rstrip("\n")
                if line.startswith("event: "):
                    event = line[7:]
                elif line.startswith("data: "):
                    self._take(event, json.loads(line[6:]))

    def _take(self, event: str | None, data: dict) -> None:
        if event == "hello":
            with self._lock:
                self.hello = data
                self._newer(data.get("state"))
            self._ready.set()
            return
        with self._lock:
            self.beats.append(data)
            self._newer(data.get("state"))
        if self.on_beat is not None:
            self.on_beat(self, data)
        if self.pace and data.get("kind") == "line":
            time.sleep(int(data.get("ms") or 0) / 1000)
        self.post("heard", {"seq": data["seq"]})

    def _newer(self, state: dict | None) -> None:
        if state and state.get("v", 0) >= self.last_v:
            self.state = state
            self.last_v = state.get("v", 0)

    @property
    def me(self) -> str:
        return (self.hello or {}).get("me", {}).get("id", self.client)

    def seat(self) -> int | None:
        """My first seat in the newest snapshot."""
        state = self.get_state()
        mine = [s for s in state.get("seats", []) if s.get("owner") == self.me]
        return mine[0]["id"] if mine else None

    # --- requests --------------------------------------------------------------------------------------------------

    def post(self, route: str, body: dict) -> tuple[int, dict]:
        data = json.dumps(body).encode()
        headers = {"Content-Type": "application/json", **self.headers}
        request = urllib.request.Request(f"{self.base}/api/{route}", data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=30) as answer:
                return answer.status, json.loads(answer.read() or b"{}")
        except urllib.error.HTTPError as refused:
            return refused.code, json.loads(refused.read() or b"{}")

    def get_state(self) -> dict:
        request = urllib.request.Request(f"{self.base}/api/state", headers=self.headers)
        with urllib.request.urlopen(request, timeout=30) as answer:
            return json.loads(answer.read())

    def name(self, name: str):
        return self.post("name", {"name": name})

    def claim(self, hero: str):
        return self.post("claim", {"hero": hero})

    def begin(self):
        return self.post("begin", {})

    def new(self, campaign: str, mode: str):
        return self.post("new", {"campaign": campaign, "mode": mode})

    def menu(self):
        return self.post("menu", {})

    def say(self, text: str, seat: int | None = None):
        return self.post("say", {"seat": seat or self.seat(), "text": text})

    def walk(self, cell, seat: int | None = None):
        return self.post("walk", {"seat": seat or self.seat(), "cell": list(cell)})

    def attack(self, target: str, attack: str | None = None, seat: int | None = None):
        body = {"seat": seat or self.seat(), "target": target}
        if attack:
            body["attack"] = attack
        return self.post("attack", body)

    def travel(self, exit_cell, seat: int | None = None):
        return self.post("travel", {"seat": seat or self.seat(), "exit": list(exit_cell)})

    def end_turn(self, seat: int | None = None):
        return self.post("end_turn", {"seat": seat or self.seat()})

    def wait_floor_open(self, timeout: float = 120.0, after_v: int = 0) -> bool:
        """Poll the table until its floor is open in a snapshot of version `after_v` or later."""
        deadline = time.monotonic() + timeout
        time.sleep(0.2)
        while time.monotonic() < deadline:
            state = self.get_state()
            if state["floor"]["open"] and state.get("v", 0) >= after_v:
                return True
            time.sleep(0.25)
        return False

    def beats_since(self, seq: int) -> list[dict]:
        with self._lock:
            return [b for b in self.beats if b["seq"] > seq]
