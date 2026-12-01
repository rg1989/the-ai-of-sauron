"""Everyone the party sees goes silently about their day between player actions (docs/decisions.md 2 and 2a).

    Life(table, spawn=None)     table.life; spawn(fn) runs a round's ask off the lock (a thread by default)
    .tick()                     (under the table lock, every Table.tick) faces, and maybe starts a round
    .round() -> bool            a whole round at once, no thread: the tests' way in
    .prepare() -> Plan | None   (under the lock) who is asked and the questions; None: nobody to ask
    .ask(plan) -> answers|None  (no lock) one clef-flash ask
    .pick(plan, answers) -> Rolled | None   (takes the lock) the picks rolled; the invites' questions
    .reply(rolled) -> answers|None  (no lock) one clef-flash ask of the invited partners, only when there are any
    .stage(plan, rolled, replies) -> bool  (takes the lock) the picks staged and published; False when the moment
                                passed
    .apply(plan, answers, replies=None) -> bool   pick and stage at once
    .face() -> bool             (under the lock) a figure with a hero within 2 squares turns to face them

Only with a decider (no decider: the game plays as before). Nothing runs unless the game is in play with no fight
and no cutscene, the floor open, the director idle and a player's screen online. A round runs at most every GAP
seconds and asks only the living figures the party sees now whose activity ended (each lasts LASTS seconds) and
no hero stands beside, never offering again at once what a figure just did, nor a place the party does not see;
with nobody to ask there is no call. The answer is rolled with the table's rng (`choose`); a failed or capped ask is
a uniform pick. The picks are staged on a fresh copy of the table's game and published
with `table.publish`: the floor is never touched, nobody waits. A picked chat is an invite the partner answers
(join, brush off, walk away: life_invites.py) in a second small ask. If a hostile group sees a hero after a round,
the party is noticed as after a hero's move (job `life_noticed`); so is a meeting a round made due.
"""

import copy
import logging
import threading
from dataclasses import dataclass

from game.decide.choose import choose
from game.rules import notice, sight
from game.rules.board import standing
from game.rules.grid import distance, facing
from game.table import life_invites, triggers
from game.table.life_chats import AGAIN, chat_seconds
from game.table.life_options import Pick, hero_near, home_of, living, options_of, question, state_of
from game.table.life_stage import face_heroes, stage_picks
from game.table.stagehand import Stagehand

log = logging.getLogger("game.table.life")

MODEL = "clef-flash"
GAP = 6.0  # seconds between two rounds
LASTS = (20.0, 45.0)  # seconds an activity lasts
CHAT_REST = 1.0  # seconds both speakers stay busy after their exchange has played


@dataclass(frozen=True)
class Plan:
    generation: int
    options: dict  # figure id -> [Activity]
    questions: dict
    state: str


@dataclass(frozen=True)
class Rolled:
    picks: list  # [Pick]
    questions: dict  # the invited partners' reply questions ({} when nobody was invited)
    state: str


def _thread(fn) -> None:
    threading.Thread(target=fn, name="life", daemon=True).start()


class Life:
    def __init__(self, table, spawn=None):
        self.table = table
        self.spawn = spawn or _thread
        self.generation = table.generation
        self.until: dict[str, float] = {}  # figure id -> when its activity ends
        self.doing: dict[str, tuple[str, float]] = {}  # figure id -> (words, since)
        self.homes: dict = {}
        self.chatted: dict[tuple[str, int], float] = {}  # (figure id, exchange index) -> when it was played
        self.talking: dict[str, float] = {}  # figure id -> when its exchange ends
        self.last_round: float | None = None
        self.running = False
        self.asks = 0

    def calm(self) -> bool:
        """(Under the lock.) Life may show now."""
        table, game = self.table, self.table.game
        if table.decider is None or game.phase != "play" or game.fight is not None or game.cutscene is not None:
            return False
        if table.pausers:  # the game menu is open: the whole table stands still (docs/SPEC.md 5b, Pause)
            return False
        return table.floor.reason is None and not table.director.busy() and bool(table.online_ids())

    def tick(self) -> None:
        self._fresh()
        if not self.calm():
            return
        self.face()
        now = self.table.clock()
        if self.running or (self.last_round is not None and now - self.last_round < GAP):
            return
        self.last_round = now
        plan = self.prepare()
        if plan is None:
            return
        self.running = True
        self.spawn(lambda: self._carry(plan))

    def _carry(self, plan: Plan) -> None:
        try:
            self._play(plan)
        except Exception:  # noqa: BLE001 - a bad round must not stop the table
            log.exception("life round failed")
        finally:
            with self.table.lock:
                if self.generation == plan.generation:  # a new game's round keeps its own flag
                    self.running = False

    def _fresh(self) -> None:
        if self.generation != self.table.generation:
            self.__init__(self.table, self.spawn)

    # --- a round ----------------------------------------------------------------------------------------------

    def round(self) -> bool:
        with self.table.lock:
            self._fresh()
            plan = self.prepare() if self.calm() else None
        if plan is None:
            return False
        return self._play(plan)

    def _play(self, plan: Plan) -> bool:
        rolled = self.pick(plan, self.ask(plan))
        if rolled is None:
            return False
        return self.stage(plan, rolled, self.reply(rolled))

    def prepare(self) -> Plan | None:
        game, content, now = self.table.game, self.table.content, self.table.clock()
        alive = living(game, content)
        seen = sight.seen(game, content)
        due = [f for f in alive if self.until.get(f.id, 0.0) <= now and hero_near(game, f) is None]
        if not due:
            return None
        free = [f for f in alive if self.talking.get(f.id, 0.0) <= now and not _beside_hero(game, f)]
        options, questions = {}, {}
        for fig in due:
            home = home_of(fig, content, self.homes)
            offered = options_of(fig, content, home, free, seen, self._spent(fig.id, now), game=game)
            options[fig.id] = self._not_again(fig.id, offered)
            questions[fig.id] = question(fig, options[fig.id])
        return Plan(self.table.generation, options, questions, state_of(game, content, due, self.doing, now))

    def _spent(self, who: str, now: float) -> set[int]:
        """Its exchanges played in the last AGAIN seconds: not offered again yet."""
        return {index for (fid, index), when in self.chatted.items() if fid == who and now - when < AGAIN}

    def _not_again(self, who: str, offered: list) -> list:
        """What it just did is not offered at once (seen live: Clef picked the same sneeze three rounds running)."""
        last = self.doing.get(who, ("", 0.0))[0]
        return [activity for activity in offered if activity.words != last] or offered

    def ask(self, plan: Plan):
        decider = self.table.decider
        if decider is None:
            return None
        self.asks += 1
        return decider.ask(MODEL, plan.state, plan.questions)

    def apply(self, plan: Plan, answers, replies=None) -> bool:
        rolled = self.pick(plan, answers)
        return rolled is not None and self.stage(plan, rolled, replies)

    def pick(self, plan: Plan, answers) -> Rolled | None:
        table = self.table
        with table.lock:
            if table.generation != plan.generation or not self.calm():
                return None
            game = table.game
            alive = {f.id for f in living(game, table.content)}
            picks = self._picks(game, plan, answers or {}, alive)
            invited = [game.figures[p.activity.partner] for p in picks if p.activity.kind == "chat"]
            state = state_of(game, table.content, invited, self.doing, table.clock()) if invited else ""
            return Rolled(picks, life_invites.questions_of(game, picks), state)

    def reply(self, rolled: Rolled):
        decider = self.table.decider
        if decider is None or not rolled.questions:
            return None
        self.asks += 1
        return decider.ask(MODEL, rolled.state, rolled.questions)

    def stage(self, plan: Plan, rolled: Rolled, replies) -> bool:
        table = self.table
        with table.lock:
            if table.generation != plan.generation or not self.calm():
                return False
            stage = Stagehand(copy.deepcopy(table.game), table.content, table.rng, table.view)
            alive = {f.id for f in living(stage.game, table.content)}
            picks = life_invites.resolve(stage.game, rolled.picks, replies, table.rng)
            picks = [p for p in picks if _still_free(stage.game, p, alive)]  # a hero may have come near
            homes = {p.who: home_of(stage.game.figures[p.who], table.content, self.homes) for p in picks}
            outcomes = stage_picks(stage, picks, homes, alive)
            self._answered(stage.game, picks, outcomes)
            events = stage.take()
            if events:
                table.publish(events, stage.game)
            self._notice()
            return bool(events)

    def _picks(self, game, plan: Plan, answers: dict, alive: set) -> list[Pick]:
        rng, now = self.table.rng, self.table.clock()
        picks = []
        for who, options in plan.options.items():
            if who not in alive or hero_near(game, game.figures[who]) is not None:
                continue
            activity = _picked(answers.get(who), options, rng)
            picks.append(Pick(who, activity))
            self._busy(who, activity.words, now + rng.uniform(*LASTS), now)
        picks = _with_partners(picks)
        log.info("life: %s", "; ".join(f"{p.who} {p.activity.words}" for p in picks) or "nobody")
        return picks

    def _answered(self, game, picks: list[Pick], outcomes: dict[str, str] | None = None) -> None:
        """(Under the lock.) The invites answered: who is busy, and for how long. An exchange tried rests AGAIN s
        for its starter, whatever the answer."""
        rng, now = self.table.rng, self.table.clock()
        for pick in picks:
            if pick.activity.kind == "away":
                self._busy(pick.who, pick.activity.words, now + rng.uniform(*LASTS), now)
            if pick.activity.kind != "chat":
                continue
            who, partner = pick.who, pick.activity.partner
            self.chatted[(who, pick.activity.chat)] = now
            actual = outcomes.get(who, pick.reply) if outcomes is not None else pick.reply
            log.info("life: %s answers %s's invite: %s", partner, who, actual)
            if actual == life_invites.JOIN:
                ends = now + chat_seconds(pick.activity.lines)
                self.talking[who] = self.talking[partner] = ends
                self._busy(partner, f"chatting with {game.figures[who].name}", ends + CHAT_REST, now)

    def _busy(self, who: str, words: str, until: float, now: float) -> None:
        self.until[who] = max(until, self.until.get(who, 0.0))
        self.doing[who] = (words, now)

    def _notice(self) -> None:
        """(Under the lock.) A hostile that sees a hero notices the party, as after a move; a meeting the round
        made due plays in that job's settle (play1: "The lord at the door" waited for the next walk)."""
        game, content = self.table.game, self.table.content
        if game.fight is None and (notice.noticed(game, content) or triggers.due(game, content, "settle")):
            self.table.run("life_noticed", "dm")

    # --- a hero comes near ------------------------------------------------------------------------------------

    def face(self) -> bool:
        table = self.table
        if not self.calm():
            return False
        alive = living(table.game, table.content)
        near = [f for f in alive if hero_near(table.game, f) is not None]
        for fig in near:
            self.until[fig.id] = 0.0  # it stops what it was doing: asked again once no hero is near
            self.doing.pop(fig.id, None)
        if not any(fig.facing != facing(fig.cell, hero_near(table.game, fig).cell) for fig in near):
            return False  # all already face their hero: no copy of the game every tick
        stage = Stagehand(copy.deepcopy(table.game), table.content, table.rng, table.view)
        turned = face_heroes(stage, [stage.game.figures[f.id] for f in near])
        if turned:
            table.publish(stage.take(), stage.game)
        return bool(turned)


def _beside_hero(game, fig) -> bool:
    return any(h.side == "hero" and standing(h) and distance(h.cell, fig.cell) <= 1 for h in game.here())


def _still_free(game, pick: Pick, alive: set) -> bool:
    """(Under the lock, at stage time.) Still living, and no hero has come near the actor (or beside a chat partner)."""
    if pick.who not in alive or hero_near(game, game.figures[pick.who]) is not None:
        return False
    if pick.activity.kind == "chat" and pick.activity.partner:
        partner = game.figures.get(pick.activity.partner)
        if partner is not None and _beside_hero(game, partner):
            return False
    return True


def _with_partners(picks: list[Pick]) -> list[Pick]:
    """Of two chats that share a figure, the first is kept; a starter does nothing else this round. The partner's
    own pick stays until it answers the invite (life_invites.resolve)."""
    kept, taken, starters = [], set(), set()
    for pick in (p for p in picks if p.activity.kind == "chat"):
        pair = {pick.who, pick.activity.partner}
        if not pair & taken:
            taken |= pair
            starters.add(pick.who)
            kept.append(pick)
    others = [p for p in picks if p.activity.kind != "chat" and p.who not in starters]
    return kept + others


def _picked(answer, options: list, rng):
    chosen = choose(answer, rng)
    index = _index(chosen, len(options))
    return options[index] if index is not None else rng.choice(options)


def _index(option, count: int):
    if not isinstance(option, str) or not option.startswith("a") or not option[1:].isdigit():
        return None
    index = int(option[1:])
    return index if index < count else None
