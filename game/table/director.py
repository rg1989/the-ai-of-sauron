"""The director: one worker thread that runs the table's jobs in order (docs/integration.md sections 1 and 4).

Each job gets a `Work`: its own deep copy of the game in a Stagehand, taken under the lock. The brain runs off the
lock; `Work.publish()` sends a batch, carries live table fields (`seats.carry_owners`), and never publishes `judged`.
When the job ends the floor waits for every online owner's screen (`floor.reply_done`). A job of a replaced game
publishes nothing and stops. End turn pressed during that hero's own job is kept as `table.end_pending` and done when
the job settles; a job that trips or runs past JOB_LIMIT ends with `recover`.
"""

import copy
import logging
import queue
import threading

from game.dm.turn import LOST, Outcome, answer
from game.table import creatures, jobs, romance_pace, seats
from game.table.publish import played_ms
from game.table.stagehand import Stagehand

log = logging.getLogger("game.table.director")

TRIPPED = "The game tripped over its own feet. Try that again."
JOB_LIMIT = 300.0  # seconds a job may run before the table gives it up (a brain call has its own deadline)


class Stale(Exception):
    """The game this job works on is no longer the table's."""


def turn_of(game) -> tuple[str, int] | None:
    """The turn being played: (whose, round), or None outside a fight."""
    battle = game.fight
    return None if battle is None else (battle.current, battle.round)


class Work:
    """One job's working copy and what it has published."""

    def __init__(self, table, generation: int):
        self.table = table
        self.content = table.content
        self.generation = generation
        with table.lock:
            self._fresh()
            self.stage = Stagehand(copy.deepcopy(table.game), table.content, table.rng, self._view, self._level)
            self.stage.decider = table.decider  # the job's choices may ask the decider (docs/decisions.md 3-6)
            self.stage.judge = table.judge  # a player's line is judged by the DM's own model (patience_judge.py)
        self.beats: list[dict] = []

    @property
    def game(self):
        return self.stage.game

    def _fresh(self) -> None:
        if self.table.generation != self.generation:
            raise Stale

    def _view(self, game) -> dict:
        """The snapshot of a copy with the table's floor, who is online and live table fields, read under the lock."""
        with self.table.lock:
            seats.carry_owners(self.table.game, game)
            return self.table.view(game)

    def _level(self) -> str:
        """The table's difficulty now (the copy's roll takes it: game/table/stage_attack.py)."""
        with self.table.lock:
            return self.table.game.difficulty

    def publish(self) -> list[dict]:
        """Send what the stage recorded since the last batch. The table gets its own copy: the job's stays its own."""
        events = self.stage.take()
        with self.table.lock:
            beats = []
            if events:
                self._fresh()
                published = copy.deepcopy(self.stage.game)
                published.judged = None
                beats = self.table.publish(events, published)
            seats.carry_owners(self.table.game, self.stage.game)
        self.beats += beats
        return beats

    def busy(self, reason: str, why: str | None = None) -> None:
        """Publish what is pending, close the floor for this reason and show it (one state beat)."""
        self.publish()
        with self.table.lock:
            self._fresh()
            self.table.floor.busy(reason, why)
            self.table.publish_state()

    def take_end_pending(self) -> bool:
        """True (and cleared) when End turn was pressed for the turn this copy is on."""
        with self.table.lock:
            self._fresh()
            turn = turn_of(self.stage.game)
            if turn is None or self.table.end_pending != turn:
                return False
            self.table.end_pending = None
            return True

    def clear_end_pending(self) -> None:
        with self.table.lock:
            self._fresh()
            self.table.end_pending = None

    def answer(self, hero=None, said=None, instruction=None) -> Outcome:
        """One DM answer on the working copy (game/dm/turn.py), published. A brain failure is its toast."""
        self.publish()
        self.table._saver.flush()
        self.stage.said = (hero, said) if hero and said else None  # a persuasion check weighs them (stage_check)
        try:
            outcome = answer(self.stage, self.content, self.table.brain, hero, said, instruction)
        finally:
            self.stage.game.judged = None
        romance_pace.after_answer(self.stage.game, self.content, hero, said, outcome)
        self.stage.said, self.stage.events = None, outcome.events
        _log_answer(self.table.brain, outcome, "answer" if said else "ask")
        self.publish()
        return outcome

    def tell(self, instruction: str, plain=()) -> Outcome:
        """The DM tells what the engine did (an engine ask: no act but an emote runs); when the brain fails, code
        writes the plain lines instead."""
        self.publish()
        self.table._saver.flush()
        trial = self.stage.fork()
        outcome = answer(trial, self.content, self.table.brain, None, None, instruction)
        _log_answer(self.table.brain, outcome, "tell")
        if outcome.failed:
            for text in plain:
                self.stage.line("narrator", text)
        else:
            self.stage.game = trial.game
            self.stage.events = outcome.events
        self.publish()
        return outcome


def _log_answer(brain, outcome: Outcome, what: str) -> None:
    last = getattr(brain, "last", {}) or {}
    flags = (
        (", used the action" if outcome.used_action else "")
        + (", ended the turn" if outcome.end_turn else "")
        + (", FAILED" if outcome.failed else "")
    )
    log.info(
        "dm %s: %.1f s, %d calls, in=%s out=%s, dropped %d%s",
        what,
        outcome.seconds,
        outcome.calls,
        last.get("input_tokens", "?"),
        last.get("output_tokens", "?"),
        len(outcome.dropped),
        flags,
    )


def recover(table, text: str) -> None:
    """(Under the table lock.) A job tripped or was given up: show `text`, end the creature turns until a hero's
    turn (or the fight), and open the floor, so the table never waits on a turn nobody will play."""
    stage = Stagehand(copy.deepcopy(table.game), table.content, table.rng, table.view)
    stage.toast(text)
    if creatures.over(stage.game):
        stage.finish_fight()
    for _ in range(len(stage.game.fight.order) if stage.game.fight else 0):
        if not creatures.creature_now(stage.game):
            break
        log.warning("%s's turn ends: its job did not finish", stage.game.fight.current)
        stage.end_turn()
    table.end_pending = None
    table.floor.open()
    table.publish(stage.take(), stage.game)
    table.publish_state()


def give_up(table) -> None:
    """(Under the table lock.) The job in hand is stuck: its game goes stale (it publishes nothing when its brain
    call returns), a new director takes the next jobs, and the table goes on."""
    log.error("a job ran past %.0f s: given up", JOB_LIMIT)
    table.generation += 1
    table.director.abandon()
    table.director = Director(table)
    recover(table, LOST)


class Director:
    def __init__(self, table):
        self.table = table
        self._queue: queue.Queue = queue.Queue()
        self._turns: list = []  # the turn (turn_of) each job queued or running was queued on, in order
        self._idle = threading.Condition()
        self._started: float | None = None  # the table clock when the job in hand began
        self._closed = True
        self._thread = threading.Thread(target=self._loop, name="director", daemon=True)
        self._thread.start()

    def add(self, job: str, *args) -> None:
        """Queue a job by its name in jobs.JOBS, for the game being played now."""
        if job not in jobs.JOBS:
            raise ValueError(f"no job {job!r}")
        with self.table.lock, self._idle:
            self._turns.append(turn_of(self.table.game))
            self._queue.put((job, args, self.table.generation))

    def busy(self) -> bool:
        with self._idle:
            return bool(self._turns)

    def serves(self, turn) -> bool:
        """A job queued or running was queued on this turn."""
        with self._idle:
            return turn is not None and turn in self._turns

    def overdue(self, now: float) -> bool:
        started = self._started
        return started is not None and now - started > JOB_LIMIT

    def wait_idle(self, timeout: float = 10.0) -> bool:
        with self._idle:
            return self._idle.wait_for(lambda: not self._turns, timeout)

    def stop(self, timeout: float = 5.0) -> None:
        self._queue.put(None)
        self._thread.join(timeout)

    def abandon(self) -> None:
        """The job in hand is given up (its game is stale now): this thread stops after it."""
        self._queue.put(None)

    def _loop(self) -> None:
        while (item := self._queue.get()) is not None:
            self._run(*item)

    def _run(self, job: str, args: tuple, generation: int) -> None:
        self._closed = False
        try:
            self._do(job, args, generation)
        except Stale:
            log.info("job %s dropped: its game is no longer the table's", job)
        except Exception:  # noqa: BLE001 - one bad job must not stop the table
            log.exception("job %s failed", job)
            self._tripped(generation)
        finally:
            with self.table.lock:
                self._close()

    def _close(self) -> None:
        """(Under the table lock.) The job in hand is done: it no longer counts as busy."""
        if self._closed:
            return
        self._closed = True
        self._started = None
        with self._idle:
            self._turns.pop(0)
            self._idle.notify_all()

    def _do(self, job: str, args: tuple, generation: int) -> None:
        work = Work(self.table, generation)
        with self.table.lock:
            work._fresh()
            self._started = self.table.clock()
            self.table.publish_state()
        jobs.JOBS[job](work, *args)
        work.publish()
        self._finish(work)

    def _finish(self, work: Work) -> None:
        """The job is done: End turn pressed for the turn being played is done now, else the floor waits for the
        screens."""
        table = self.table
        with table.lock:
            work._fresh()
            pending = table.end_pending
            if pending is not None and pending == turn_of(table.game):
                self._late_end_turn()  # queued while this job still counts: idle never shows between the two
                self._close()
                return
            self._close()
            if pending is not None and not self.serves(pending):
                table.end_pending = None  # its turn is over: it was for no job that is still to run
            last = work.beats[-1]["seq"] if work.beats else table.beats.last_seq()
            table.floor.reply_done(last, played_ms(work.beats), table.owners_online(), table.clock())
            table.publish_state()

    def _late_end_turn(self) -> None:
        """End turn was pressed after the job settled: end the turn now and let the creatures go."""
        table = self.table
        table.end_pending = None
        stage = Stagehand(copy.deepcopy(table.game), table.content, table.rng, table.view)
        stage.end_turn()
        table.floor.busy("turn")
        table.publish(stage.take(), stage.game)
        self.add("after_turn")

    def _tripped(self, generation: int) -> None:
        table = self.table
        with table.lock:
            if table.generation != generation:
                return
            recover(table, TRIPPED)
