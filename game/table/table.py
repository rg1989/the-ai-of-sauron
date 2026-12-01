"""The table: one game, one lock, the director and the ticker (docs/integration.md section 1).

`Table` is what the HTTP server talks to (game/server/http.py, the Table protocol): hello, state, is_host, subscribe,
unsubscribe, command, watch (a read), audio, transcribe, listening (where the server listens: the invite). It holds
the game (the state), every campaign's content (`contents`, by campaign id) and the chosen one's (`content`: the
first's in the menu; a new game or a loaded game in play sets it), the clients, the floor, the beats, the speaker
and the brain behind one RLock, with an injectable clock and rng.

- Commands (game/table/commands.py) take the lock, check, change a copy, publish and return. They never call the
  brain or wait for a voice: what the game does by itself afterwards is a job for the director thread
  (game/table/director.py), which works on its own deep copy and publishes in batches.
- publish(events, game): under the lock the copy becomes the game, its beats are numbered and voiced
  (game/table/publish.py), sent to every stream and the game is saved to <saves>/current.json. What commands may
  change while a job runs (the host, the owners' names) is carried into the copy, so a job's older copy never
  undoes it. Every state beat is saved; a restart continues a game in play, else is the menu (v and seq rising).
- A ticker thread calls tick() every TICK seconds: the floor's wait for screens (online ones only), presence and a
  pausing player gone (game/table/pausing.py) publish a state beat; a job past JOB_LIMIT is given up. `end_pending`
  (End turn pressed while the DM answers that hero: the turn it was pressed on) lives here, not in the copied game.
- At load (game/table/saved.py) an unfinished scene plays again, or the creatures go on. Life (game/table/life.py):
  with a decider, the figures the party sees go about their day between actions, never while the table is
  paused; it never touches the floor.
"""

import logging
import secrets
import threading
import time
from collections.abc import Mapping
from dataclasses import asdict
from pathlib import Path

from game.content.model import Content
from game.rules import sight
from game.state import store
from game.table import campaigns, commands, creatures, hearing, pausing, saved, seats, setup, shown, slots, watch_read
from game.table.beats import Beats
from game.table.bg import Background, Saver
from game.table.brief import brief
from game.table.clients import Clients
from game.table.director import Director, give_up
from game.table.errors import Refused
from game.table.floor import Floor
from game.table.identity import Player
from game.table.invite import Address, invite, wifi_ip
from game.table.life import Life
from game.table.publish import beats_of

log = logging.getLogger("game.table")

TICK = 0.5  # seconds between two ticks
HELLO_LINES = 40
SAVE_NAME = "current.json"


def new_game_id(now=None) -> str:
    return time.strftime("g-%Y%m%d-%H%M%S", time.localtime(now))


class Table:
    def __init__(
        self,
        content: Content | Mapping[str, Content],
        brain,
        speaker,
        saves,
        clock=time.monotonic,
        rng=None,
        game_ids=new_game_id,
        hear=None,
        ticker: bool = True,
        decider=None,
        judge=None,
        resume: bool = True,  # False (the server): a game left in play is kept as a save, the table starts at the menu
    ):
        """`content`: one Content, or every campaign's by its id (game/content/library.py load_all); `hear(audio,
        ext, hint) -> text` is speech to text (game/voice/stt.py if None); `decider`: game/decide/; `judge`: the brain
        that judges a player's line (game/table/patience_judge.py; the server passes the DM's own)."""
        self.contents = campaigns.library(content)  # every campaign the story selector lists, by its id
        self.content = next(iter(self.contents.values()))  # the content the game plays with: the chosen campaign's
        self.brain = brain
        self.speaker = speaker
        self.saves = Path(saves)
        self.clock = clock
        self.rng = rng if rng is not None else secrets.SystemRandom()
        self.game_ids = game_ids
        self.hear = hear
        self.decider = decider
        self.judge = judge
        self.lock = threading.RLock()
        self.clients = Clients()
        self.floor = Floor()
        self.pausers = pausing.Pausers()  # who has the game menu open in play: the whole table pauses
        self.end_pending: tuple[str, int] | None = None
        self.invite = invite(Address(), wifi_ip)  # this Mac on 8800 until the server says where it listens
        self.generation = 0  # +1 for every new game (or a job given up): a job of an older one publishes nothing
        self._interrupted: str | None = None  # the cutscene the loaded game was in
        self.kept_save: str | None = None  # the save a game left in play was kept as at this start (game/__main__.py)
        self.game = self._load_or_new()
        if not resume:
            self.game = self._kept_aside(self.game)
        self.beats = Beats(lambda: self.game)
        self._seen_online: frozenset = frozenset()
        self.director = Director(self)
        self._bg = Background("feelings")
        self._saver = Saver("table-save")
        self.life = Life(self)  # everyone the party sees goes about their day (game/table/life.py)
        self._stopping = threading.Event()
        self._ticker = threading.Thread(target=self._tick_loop, name="ticker", daemon=True) if ticker else None
        self._resume()
        if self._ticker is not None:
            self._ticker.start()

    # --- the game on disk ------------------------------------------------------------------------------------------

    @property
    def save_path(self) -> Path:
        return self.saves / SAVE_NAME

    def _load_or_new(self):
        """Only a game in play goes on, with its campaign's content; a saved lobby, a saved menu or no save is the
        menu (docs/SPEC.md 5b), and so is a game of a campaign this table does not hold (game/table/saved.py)."""
        game, self._interrupted = saved.load(self.save_path)
        game = saved.of_known_campaign(game, self.contents, self.save_path)
        if game is not None and game.phase == "play":
            self.content = self.contents[game.act]
        return setup.at_start(game, self.content)

    def _kept_aside(self, game):
        """A start from nothing loads no game (owner, 2026-11-22): one left in play becomes a save under its
        characters (game/table/slots.py) and the table starts at the menu, with the same difficulty."""
        if game.phase != "play":
            return game
        meta = slots.write(self.saves, game, self.content)
        log.info("the game left in play is kept as the save %s; the table starts at the menu", meta["name"])
        self.kept_save = meta["name"]
        self._interrupted = None
        menu = setup.menu_game(game.difficulty, v=game.v + 1, seq=game.seq)
        store.save(menu, self.save_path)  # a second start does not keep the same game twice
        return menu

    def _resume(self) -> None:
        """A loaded game goes on: a scene it never finished plays (again), or the creatures take their turns."""
        scene = saved.unfinished_scene(self.game, self.content, self._interrupted)
        if scene is not None:
            log.info("the loaded game plays the scene %s", scene.id)
            self.run("play_scene", "cutscene", scene.id)
        elif self.game.phase == "play" and creatures.creature_now(self.game):
            self.run("after_turn", "turn")

    def save(self) -> None:
        self._saver.flush()
        store.save(self.game, self.save_path)

    def _keep(self) -> None:
        """Save, and go on when the disk refuses: the game in memory is the truth, the next save tries again."""
        if "save" in self.__dict__ or type(self).save is not Table.save:
            try:
                self.save()
            except OSError as err:
                log.error("the game could not be saved to %s: %s", self.save_path, err)
            return
        data, path = asdict(self.game), self.save_path
        self._saver.schedule(lambda: _write_save(data, path))

    # --- what every screen sees ------------------------------------------------------------------------------------

    def online_ids(self) -> list[str]:
        now = self.clock()
        return [who for who in self.clients.ids() if self.clients.online(who, now)]

    def owners_online(self) -> dict[str, str]:
        """The online owners of seats: player id -> the name their screen is waited for by."""
        online = set(self.online_ids())
        owners = {}
        for seat in self.game.seats:
            if seat.owner and seat.owner in online and seat.owner not in owners:
                hero = self.game.figures.get(seat.hero)
                owners[seat.owner] = (
                    self.clients.name(seat.owner) or seat.owner_name or (hero.name if hero else seat.owner)
                )
        return owners

    def view(self, game) -> dict:
        """The snapshot of a game (the table's or a job's copy) with the table's floor and who is online."""
        return shown.view(self, game)

    def listening(self, address: Address, find_ip=wifi_ip) -> None:  # the invite of a lobby, once the server is bound
        with self.lock:
            self.invite = invite(address, find_ip)

    # --- publishing ------------------------------------------------------------------------------------------------

    def publish(self, events: list[dict], game=None) -> list[dict]:
        """Under the lock: `game` (a job's or a command's copy) becomes the game, the events are numbered, voiced
        and sent, and the game is saved. Returns the beats."""
        with self.lock:
            needs_before = any(e.get("kind") == "line" and "state" not in e for e in events)
            before = self.view(self.game) if needs_before else None
            if game is not None:
                game.v = max(game.v, self.game.v)  # a job's copy was taken at an older v: v never goes back
                seats.carry_owners(self.game, game)
                self.game = game
            sight.remember(self.game, self.content)
            beats = beats_of(self, events, before)
            self.beats.publish(beats)
            self._keep()
            return beats

    def publish_state(self, **fields) -> dict:
        """One state beat of the game now (the floor, who is online or the level changed); `fields` go on it."""
        with self.lock:
            self.game.v += 1
            sight.remember(self.game, self.content)
            beat = self.beats.make("state", **fields)
            beat["state"] = self.view(self.game)
            beat["state"]["seq"] = beat["seq"]
            self.beats.publish([beat])
            self._keep()
            return beat

    def run(self, job: str, reason: str = "dm", *args) -> None:
        """Close the floor and give the director a job (game/table/jobs.py names them)."""
        with self.lock:
            self.floor.busy(reason)
            self.director.add(job, *args)

    # --- the http.Table protocol -----------------------------------------------------------------------------------

    def hello(self, player: Player) -> dict:
        with self.lock:
            me = {
                "id": player.id,
                "name": self.clients.name(player.id) or player.name,
                "host": seats.is_host(self.game, player.id),
            }
            return {"me": me, "state": self.view(self.game), "log": self._recent_lines()}

    def _recent_lines(self) -> list[dict]:
        lines = self.beats.recent_lines(HELLO_LINES)
        if lines:
            return lines
        shown = self.game.log[-HELLO_LINES:]
        return [{"seq": ln.seq, "kind": "line", "by": ln.by, "name": ln.name, "text": ln.text} for ln in shown]

    def state(self, player: Player) -> dict:
        with self.lock:
            return self.view(self.game)

    def is_host(self, player: Player) -> bool:
        with self.lock:
            return seats.is_host(self.game, player.id)

    def subscribe(self, player: Player):
        with self.lock:
            self.clients.opened(player.id, player.name)
            if player.id and (self.game.host is None or (player.id == "host" and self.game.host != "host")):
                self.game.host = player.id
            q = self.beats.subscribe(player.id)
            self._presence()
            return q

    def unsubscribe(self, player: Player, q) -> None:
        with self.lock:
            self.beats.unsubscribe(q)
            self.clients.closed(player.id, self.clock())

    def command(self, player: Player, kind: str, args: dict) -> dict:
        started = time.monotonic()
        try:
            with self.lock:
                result = commands.run(self, player, kind, args)
        except Refused as refused:
            log.info("cmd %s %s by %s: refused %s (%s)", kind, brief(args), player.id, refused.status, refused.reason)
            raise
        log.info("cmd %s %s by %s: ok in %.3f s", kind, brief(args), player.id, time.monotonic() - started)
        return result

    def watch(self, player: Player, figure: str) -> dict:
        """What a figure watches (GET /api/watch: game/table/watch_read.py)."""
        with self.lock:
            return watch_read.watch(self.game, self.content, player.id, figure)

    def audio(self, rel: str, timeout: float) -> bytes | None:
        return self.speaker.wait(rel, timeout) if self.speaker is not None else None

    def transcribe(self, player: Player, seat: int, audio: bytes, ext: str) -> str:
        return hearing.transcribe(self, player, seat, audio, ext)

    # --- time ------------------------------------------------------------------------------------------------------

    def tick(self) -> None:
        """The floor's wait for screens, and who is online: a change publishes one state beat. A job running past
        its limit is given up. Then life (its ask runs off the lock)."""
        with self.lock:
            now = self.clock()
            if self.director.overdue(now):
                give_up(self)
            online = set(self.online_ids())
            changed = pausing.tick(self, online, now) | self.floor.tick(now, online)
            if not self._presence() and changed:
                self.publish_state()
            self.life.tick()

    def _presence(self) -> bool:
        online = frozenset(self.online_ids())
        if online == self._seen_online:
            return False
        self._seen_online = online
        self.publish_state()
        return True

    def _tick_loop(self) -> None:
        while not self._stopping.wait(TICK):
            try:
                self.tick()
            except Exception:  # noqa: BLE001 - the ticker must outlive one bad tick
                log.exception("tick failed")

    def idle(self, timeout: float = 10.0) -> bool:
        """True once the director and post-turn tasks have nothing queued or running (tests and tools wait on it)."""
        return self.director.wait_idle(timeout) and self._bg.wait_idle(timeout) and self._saver.flush(timeout)

    def stop(self, timeout: float = 5.0) -> None:
        """Stop the ticker, director, background tasks and saver, and close every stream."""
        self._stopping.set()
        self.director.stop(timeout)
        if self._ticker is not None:
            self._ticker.join(timeout)
        self._bg.stop(timeout)
        self._saver.stop(timeout)
        self.beats.publish([None])


def _write_save(data: dict, path: Path) -> None:
    try:
        store.save_data(data, path)
    except OSError as err:
        log.error("the game could not be saved to %s: %s", path, err)
