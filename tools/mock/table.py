"""The mock's one table: players, seats, the state, the floor, and the beats sent to every screen.

The shapes follow docs/contracts.md (the snapshot, the beats). Added for the play screen, and noted for the server
builders: the lobby snapshot carries "ready" (the ready heroes with taken_by) and "players". "map" is as
game/state/view.py sends it (zone, doors_open, blocked): the screen reads the zone's name and exits from the zone
file. A screen that connects gets its hello and no beat of its own (the state beat that tells the other screens
comes before its hello), so the screen must report the hello's seq heard by itself.
"""

import copy
import queue
import threading
from pathlib import Path

from tools.mock import cast
from tools.mock.zone import exits_of, load_zone

FIRST_ZONE = "thimblewick"
LOG_KEEP = 40
SCREENS_WAIT_S = 30.0


class Table:
    def __init__(self, root: Path):
        self.root = root
        self.lock = threading.RLock()
        self.players: dict[str, dict] = {}
        self.listeners: list[tuple[str, queue.Queue]] = []
        self.zones = {zone: load_zone(root, zone) for zone in ("thimblewick", "underburrow")}
        self.host = None
        self.seq = 0
        self.v = 0
        self.new_game()

    # ---- the game
    def new_game(self) -> None:
        self.phase = "lobby"
        self.zone = FIRST_ZONE
        self.zones_open = ["thimblewick", "underburrow"]
        self.seats: list[dict] = []
        self.figures: dict[str, dict] = {}
        self.ground: list[dict] = []
        self.fight: dict | None = None
        self.cutscene: str | None = None
        self.floor = {"open": True, "why": "", "busy": None}
        self.log: list[dict] = []
        self.reply_last = None
        self.ground_made = 0
        self.played: set[str] = set()  # cutscenes
        self.doors_open: set[str] = set()  # door cell names, for the zone the party is on

    def player(self, client: str) -> dict:
        with self.lock:
            if client not in self.players:
                number = len(self.players) + 1
                self.players[client] = {"id": client, "name": f"Player {number}", "online": 0, "heard": -1}
                if self.host is None:
                    self.host = client
            return self.players[client]

    def seat_by_id(self, seat_id) -> dict | None:
        return next((s for s in self.seats if s["id"] == seat_id), None)

    def played_by(self, seat: dict) -> str | None:
        owner = self.players.get(seat["owner"])
        return seat["owner"] if owner and owner["online"] else self.host

    # ---- the snapshot
    def snapshot(self) -> dict:
        state = {
            "v": self.v,
            "game": "g-mock",
            "phase": self.phase,
            "world": "dappled-downs",
            "act": "runaway-bestiary",
            "zone": self.zone,
            "zones_open": list(self.zones_open),
            "host": self.host,
            "seats": [self._seat_view(s) for s in self.seats],
            "figures": [f for f in self.figures.values() if f["zone"] == self.zone and f["status"] == "here"],
            "ground": [g for g in self.ground if g["zone"] == self.zone],
            "fight": self._fight_view(),
            "floor": dict(self.floor),
            "cutscene": self.cutscene,
            "pages": [],
            "map": self._map_view(),
            "seq": self.seq,
        }
        if self.phase == "lobby":
            state["ready"] = self._ready_view()
            state["players"] = self._players_view()
        return state

    def _seat_view(self, seat: dict) -> dict:
        owner = self.players.get(seat["owner"], {})
        return {
            "id": seat["id"],
            "hero": seat["hero"],
            "owner": seat["owner"],
            "owner_name": owner.get("name", ""),
            "online": bool(owner.get("online")),
            "played_by": self.played_by(seat),
        }

    def _fight_view(self) -> dict | None:
        if not self.fight:
            return None
        view = dict(self.fight)
        view["current"] = self.fight["order"][self.fight["at"]]
        return view

    def exits(self) -> list[dict]:
        """The exits of the party's zone, with whether each is open (the travel route checks them)."""
        return exits_of(self.zones[self.zone], self.zones_open)

    def _map_view(self) -> dict:
        return {
            "zone": self.zone,
            "doors_open": sorted(self.doors_open),
            "blocked": [],
        }

    def _ready_view(self) -> list[dict]:
        taken = {s["hero"]: self.players.get(s["owner"], {}).get("name", "") for s in self.seats}
        return [
            {"id": hid, "name": name, "species": species, "class": klass, "taken_by": taken.get(hid)}
            for hid, name, species, klass in cast.READY
        ]

    def _players_view(self) -> list[dict]:
        return [
            {"id": p["id"], "name": p["name"], "online": bool(p["online"]), "host": p["id"] == self.host}
            for p in self.players.values()
        ]

    # ---- beats
    def emit(self, kind: str, changed: bool = True, **fields) -> dict:
        with self.lock:
            self.seq += 1
            if changed:
                self.v += 1
            beat = {"seq": self.seq, "v": self.v, "kind": kind, **fields}
            if changed:
                beat["state"] = copy.deepcopy(self.snapshot())  # the screens get it later, from another thread
            if kind == "line":
                self.log = (
                    self.log + [{"seq": self.seq, "by": fields["by"], "name": fields["name"], "text": fields["text"]}]
                )[-LOG_KEEP:]
            for _client, inbox in self.listeners:
                inbox.put(beat)
            return beat

    def say_line(self, by: str, text: str, mood: str = "") -> dict:
        name = "Narrator" if by == "narrator" else self.figures[by]["name"]
        ms = max(1800, len(text) * 55)
        return self.emit("line", changed=False, by=by, name=name, text=text, mood=mood, audio=None, ms=ms)

    def state_beat(self) -> dict:
        return self.emit("state")

    # ---- screens
    def subscribe(self, client: str) -> tuple[queue.Queue, dict]:
        with self.lock:
            player = self.player(client)
            player["online"] += 1
            self.state_beat()  # the other screens see who came; this one's hello already shows it
            inbox: queue.Queue = queue.Queue()
            hello = {
                "me": {"id": player["id"], "name": player["name"]},
                "state": self.snapshot(),
                "log": list(self.log),
            }
            self.listeners.append((client, inbox))
            return inbox, hello

    def unsubscribe(self, client: str, inbox: queue.Queue) -> None:
        with self.lock:
            self.listeners = [entry for entry in self.listeners if entry[1] is not inbox]
            self.players[client]["online"] -= 1
            self.state_beat()

    # ---- the floor
    def close_floor(self, why: str, busy: str) -> None:
        self.floor = {"open": False, "why": why, "busy": busy}
        self.state_beat()

    def open_floor(self) -> None:
        self.reply_last = None
        self.floor = {"open": True, "why": "", "busy": None}
        self.state_beat()

    def await_screens(self) -> None:
        """The reply is out: the floor opens when every online screen has played its last beat (or after 30 s)."""
        self.reply_last = self.seq + 1
        self.floor = {"open": False, "why": "Waiting for every screen to catch up.", "busy": "screens"}
        self.state_beat()
        last = self.reply_last
        threading.Timer(SCREENS_WAIT_S, self._screens_timeout, args=(last,)).start()
        self.check_screens()

    def _screens_timeout(self, last: int) -> None:
        with self.lock:
            if self.reply_last == last:
                self.open_floor()

    def heard(self, client: str, seq: int) -> None:
        with self.lock:
            player = self.player(client)
            player["heard"] = max(player["heard"], seq)
            self.check_screens()

    def check_screens(self) -> None:
        if self.reply_last is None:
            return
        online = [p for p in self.players.values() if p["online"]]
        if all(p["heard"] >= self.reply_last for p in online):
            self.open_floor()
