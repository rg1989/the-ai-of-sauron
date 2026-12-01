"""One DM answer (docs/integration.md section 5): ask the brain, check every step on a trial copy, repair once.

    answer(stage, content, brain, hero_id, said, instruction) -> Outcome

1. Sends system + turn prompt (game/dm/prompt.py), parses steps (reply.py), and tries them on a trial copy (linting
   each say, running each do act). A check rolls and asks again with RESULT (up to MAX_CHECKS); travel/end_turn stop.
   In an engine ask (no player spoke), every act but an emote is dropped unseen, never repaired.
2. On any problem, asks once more with the refused reply and REFUSED lines (preserving RNG via RollTape). Remaining
   failed lines drop; a failed act cuts the reply there (cut.py) or asks LEAVE_OUT once for a player's words, else
   Unkept. Only a kept trial becomes state (closing any interlude and storing linted ready replies); failures toast.
"""

import logging
import time
from dataclasses import dataclass, field, replace

from game.content.model import Content
from game.dm import acts
from game.dm.acts.base import MAX_CHECKS, Ctx
from game.dm.after_gone import ended_now, gone_step
from game.dm.brain import BrainError
from game.dm.cut import cut_reply
from game.dm.detail_cap import trimmed
from game.dm.hiring import missed_hire
from game.dm.lint import lint
from game.dm.missed import missed_blow
from game.dm.prompt import system_prompt, turn_prompt
from game.dm.replies import kept as kept_replies
from game.dm.reply import Say, parse_indexed, uses_action
from game.dm.reply_room import room
from game.dm.roll_tape import RollTape
from game.rules.moves import MOVES
from game.table import stage_romance
from game.table.refusal import Refused

log = logging.getLogger("game.dm.turn")

LOST = "The DM lost the thread. Say that again."
LEAVE_OUT = (
    "These acts cannot be done now, even after a repair: leave them out, and every line that tells them as done. "
    "Send what can be done and the lines that go with it."
)
ANSWER_LIMIT = 90.0  # seconds: no new brain call after this (one call has its own deadline: game/dm/brain.py)


class Unkept(BrainError):
    """A reply kept an act that cannot be done after its repair: the whole answer is dropped."""


@dataclass
class Outcome:
    events: list[dict]
    used_action: bool = False  # in a fight, on the speaking hero's own turn: the answer used the action
    end_turn: bool = False  # the reply ended the hero's turn (end_turn act)
    travelled: bool = False  # the party went through an exit
    calls: int = 0  # brain calls
    seconds: float = 0.0
    dropped: list[str] = field(default_factory=list)  # "step n: reason" of what failed after the repair
    failed: bool = False  # the brain failed: the events are one toast


@dataclass
class Trial:
    stage: object
    ctx: Ctx
    problems: list[str] = field(default_factory=list)
    uses: bool = False
    unkept: list[str] = field(default_factory=list)  # the problems of acts (a do step that was not done)
    opens: bool = False  # the reply has a fight or attack act: its lines are linted as in a fight
    bonus_move: bool = False  # the reply ran a bonus-action move (e.g. cunning-*): LLM uses_action won't burn action
    replies: list[str] = field(default_factory=list)  # its ready replies that passed the lint


def answer(stage, content: Content, brain, hero_id=None, said=None, instruction=None, clock=time.monotonic):
    """The DM's answer to a hero's words (`said`) or to the engine's own ask (`instruction`)."""
    started = clock()
    talk = Talk(content, brain, hero_id, said, instruction, lambda: clock() - started, game=stage.game)
    try:
        kept = talk.run(stage)
    except BrainError as err:
        log.warning("the answer failed after %d calls: %s", talk.calls, err)
        stage.toast(LOST)
        stage.game.replies = []
        return Outcome(
            events=stage.take(), calls=talk.calls, seconds=clock() - started, dropped=talk.dropped, failed=True
        )
    stage.adopt(kept.stage)
    stage_romance.close_interlude(stage)  # an interlude holds its card through its own reply's lines, no longer
    stage.game.replies = kept.replies  # the ready replies of the last reply kept, linted (game/dm/replies.py)
    seconds = clock() - started
    log.info("answer: %d brain calls, %.1f s, %d dropped", talk.calls, seconds, len(talk.dropped))
    return Outcome(
        events=stage.take(),
        used_action=_used(kept, hero_id),
        end_turn=kept.ctx.end_turn,
        travelled=kept.ctx.travelled,
        calls=talk.calls,
        seconds=seconds,
        dropped=talk.dropped,
    )


def _used(kept: Trial, hero_id) -> bool:
    battle = kept.stage.game.fight
    if battle is None or hero_id is None or battle.current != hero_id:
        return False
    return kept.ctx.used or kept.uses or battle.action_used


class Talk:
    """The brain calls of one answer: a reply per part (the check hop), each with one repair round."""

    def __init__(self, content: Content, brain, hero_id, said, instruction, spent=lambda: 0.0, game=None):
        self.content = content
        self.spent = spent  # seconds this answer has taken so far
        self.brain = brain
        self.hero_id = hero_id
        self.said = (hero_id, said) if said is not None and hero_id is not None else None
        self.instruction = instruction
        self.system = system_prompt(content, game)  # a mature act's block at the game's heat (prompt_mature.py)
        self.results: list[str] = []
        self.dropped: list[str] = []
        self.calls = 0

    def ask(self, game, refused: list[str] | None = None, previous: object = None) -> object:
        if self.spent() > ANSWER_LIMIT:
            raise BrainError(f"the answer ran out of time ({self.spent():.0f} s)")
        self.calls += 1
        user = turn_prompt(
            game,
            self.content,
            self.said,
            results=self.results or None,
            refused=refused,
            instruction=self.instruction,
            previous=previous if isinstance(previous, dict) else None,
        )
        length = room(game, self.content, self.hero_id)  # a mature act's interlude asks for more (reply_room.py)
        raw = self.brain.reply(self.system, user, room=length) if length else self.brain.reply(self.system, user)
        return trimmed(raw, game, self.content)  # the Detail slider's Terse and Short, kept by code

    def run(self, stage) -> Trial:
        said = self.said[1] if self.said else None
        # a heal told needs one in this answer; in an engine ask the engine has already done what it tells
        hp_before = {fid: fig.hp for fid, fig in stage.game.figures.items()} if said is not None else {}
        base = Trial(stage.fork(), Ctx(hero=self.hero_id, said=said, hp_before=hp_before))
        for _ in range(MAX_CHECKS + 1):
            base = self.part(base)
            if base.ctx.result is None:
                break
            self.results.append(base.ctx.result)
            base.ctx.result, base.ctx.stop = None, False
        return base

    def part(self, base: Trial) -> Trial:
        """One reply, tried on a copy of `base`; repaired once; a line that still fails is dropped, an act that
        still fails cuts the reply before it, or drops the answer (Unkept) when no line is left."""
        tape = RollTape(base.stage.rng)
        raw = self.ask(base.stage.game)
        trial = attempt(base, raw, self.content, tape)
        missed = missed_blow(trial.stage.game, self.hero_id, trial.ctx.said, trial.ctx)
        if not missed and not self.results:
            missed = missed_hire(
                base.stage.game, trial.stage.game, self.content, self.hero_id, trial.ctx.said, trial.ctx
            )
        if missed:
            trial.problems.append(missed)
        if trial.problems:
            log.info("repair: %s", "; ".join(trial.problems))
            raw = self.ask(base.stage.game, refused=trial.problems, previous=raw)
            trial = attempt(base, raw, self.content, tape)
            for problem in trial.problems:
                log.warning("dropped %s", problem)
            self.dropped += trial.problems
        if trial.unkept:
            raw, trial = self.cut(base, raw, trial, tape=tape)
        trial.stage.rng = base.stage.rng
        trial.uses = base.uses or (uses_action(raw) and not (trial.bonus_move and not trial.ctx.used))
        trial.replies = kept_replies(raw, trial.stage.game, self.content)
        return trial

    def cut(self, base: Trial, raw: object, trial: Trial, last: bool = False, tape=None) -> tuple[object, Trial]:
        """The reply up to its first act still refused, tried again; when no line is left, one last call for a
        player's words (last_call), else Unkept."""
        first = min(_step_of(p) or 1 for p in trial.unkept)
        short = cut_reply(raw, first, base.stage.game)
        kept = attempt(base, short, self.content, tape) if short is not None else None
        if kept is not None and not kept.unkept:
            log.warning("cut the reply at step %d: %s", first, "; ".join(trial.unkept))
            return short, kept
        if last or self.said is None:
            raise Unkept(f"acts still refused after the repair: {'; '.join(trial.unkept)}")
        return self.last_call(base, raw, trial, tape)

    def last_call(self, base: Trial, raw: object, trial: Trial, tape=None) -> tuple[object, Trial]:
        """The brain is asked to leave out the acts that cannot be done; its reply is tried and cut once more."""
        log.info("last call: %s", "; ".join(trial.unkept))
        raw = self.ask(base.stage.game, refused=[*trial.unkept, LEAVE_OUT], previous=raw)
        again = attempt(base, raw, self.content, tape)
        for problem in again.problems:
            log.warning("dropped %s", problem)
        self.dropped += again.problems
        if again.unkept:
            return self.cut(base, raw, again, last=True, tape=tape)
        return raw, again


def attempt(base: Trial, raw: object, content: Content, tape: RollTape | None = None) -> Trial:
    """The reply's steps tried in order on a fresh copy of the base; a step that fails is skipped and noted."""
    indexed, problems = parse_indexed(raw)
    forked = base.stage.fork()
    if tape is not None:
        forked.rng = tape.reader()
    trial = Trial(forked, replace(base.ctx, spawned=0), list(problems), base.uses)
    acts_at = _act_items(raw)
    if trial.ctx.hero is None:  # an engine ask: its acts are dropped, never repaired
        trial.problems = [p for p in trial.problems if _step_of(p) not in acts_at]
    trial.unkept = [p for p in trial.problems if _step_of(p) in acts_at]
    trial.opens = any(not isinstance(step, Say) and step.act in ("fight", "attack") for _, step in indexed)
    for n, step in indexed:
        if trial.ctx.stop:
            break
        if _engine_drop(trial.ctx, step, n) or _after_gone(base.stage.game, trial.stage.game, step, n):
            continue
        found = [f"step {n}: {p}" for p in _try(trial, step, content)]
        trial.problems += found
        if not isinstance(step, Say):
            trial.unkept += found
            if not found and step.act == "move" and (m := MOVES.get(step.fields.get("move"))) and m.bonus:
                trial.bonus_move = True
    return trial


def _engine_drop(ctx: Ctx, step, n: int) -> bool:
    """In an engine ask (no player spoke) the engine has done what happened: an act other than an emote is dropped
    at once, with no repair round (a second brain call cost about 5 s live)."""
    if ctx.hero is not None or isinstance(step, Say) or acts.engine_act(step.act):
        return False
    log.info("step %d: %s dropped: the engine asked only for narration", n, step.act)
    return True


def _after_gone(before, game, step, n: int) -> bool:
    """A step of a figure an earlier step of this reply ended is dropped, not repaired (game/dm/after_gone.py)."""
    fid = gone_step(step, ended_now(before, game), game)
    if fid is None:
        return False
    what = f"a line by {fid}" if isinstance(step, Say) else f"{step.act} by {fid}"
    log.info("step %d: %s dropped: an earlier step of this reply ended them", n, what)
    return True


def _act_items(raw: object) -> set[int]:
    """The step numbers (from 1) of the reply's do items, parsed or not."""
    items = raw.get("steps") if isinstance(raw, dict) else None
    if not isinstance(items, list):
        return set()
    return {n for n, item in enumerate(items, start=1) if isinstance(item, dict) and item.get("do") is not None}


def _step_of(problem: str) -> int | None:
    """The step number a problem names ("step 3: ..."), or None."""
    head = problem.split(":", 1)[0]
    number = head.removeprefix("step ")
    return int(number) if head.startswith("step ") and number.isdigit() else None


def _try(trial: Trial, step, content: Content) -> list[str]:
    stage = trial.stage
    if isinstance(step, Say):
        said = Say(_speaker(stage.game, step.by), step.text, step.mood)
        fighting = trial.opens or stage.game.fight is not None  # nobody is told down before the dice
        problems = lint(said, stage.game, content, hp_before=trial.ctx.hp_before or None, fighting=fighting)
        if problems:
            return problems
        return _guarded(lambda: stage.line(said.by, said.text, said.mood))
    return _guarded(lambda: acts.apply(stage, step.act, step.fields, trial.ctx))


def _guarded(run) -> list[str]:
    """A refusal is the DM's to repair; any other error is a bug in the engine and raises."""
    try:
        run()
    except Refused as refused:
        return [refused.reason]
    return []


def _speaker(game, by: str) -> str:
    """The narrator, or a figure id; a name of a figure standing here is taken as its id."""
    if by.lower() == "narrator":
        return "narrator"
    if by in game.figures:
        return by
    named = [f for f in game.here() if f.name.lower() == by.lower()]
    return named[0].id if len(named) == 1 else by
