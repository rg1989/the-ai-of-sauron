"""A fight a group's notice starts is told together with its first blows, never before the dice (the lead's run,
recordings/mine/after1/beats.jsonl [132]-[139]): Gorp noticed Nina below the well, the DM was asked to tell the
notice before any die was rolled, and it told "His claws catch Nina across the knee" and "Nina is down", then the
dice said Gorp missed. Now the creature turns run first and ONE tell carries the notice and what the dice did.
"""

from game.table import creatures, jobs, telling
from tests.table.real_world import kinds_of, real_game
from tests.table.test_rematch_table import THIEVES_FAST, Work, lost_on_well_lane

# The initiative of the four (thieves fast), then natural 1s: every creature blow misses, no damage die is rolled.
MISSES = (*THIEVES_FAST, *([1] * 40))


class Watching(Work):
    """A Work that also keeps the board events made before each tell (what the DM could be told)."""

    def __init__(self, game):
        super().__init__(game)
        self.before: list[list[str]] = []
        self.plains: list[list[str]] = []
        self.fighting: list[bool] = []  # a fight was on when the DM was told (the down lint is on only then)
        self.lines_before: list[list[str]] = []

    def tell(self, ask, plain=()):
        self.before.append(kinds_of(self.stage.events))
        self.plains.append(list(plain))
        self.fighting.append(self.game.fight is not None)
        self.lines_before.append([e["text"] for e in self.stage.events if e["kind"] == "line"])
        super().tell(ask, plain)


def below_the_well() -> Watching:
    """The party lost on Well Lane; the thieves wait below; this is a first fight against them (no rematch)."""
    lost = lost_on_well_lane()
    work = Watching(lost.game)
    work.game.bested_by = []
    work.stage.rng.rolls[:] = MISSES
    return work


def arrive_below(work: Watching) -> None:
    work.stage.travel("J26")
    jobs.arrive(work)


def notice_asks(work: Watching) -> list[int]:
    return [n for n, ask in enumerate(work.asked) if "notice" in ask]


def test_one_tell_carries_the_notice_and_then_the_real_blows():
    work = below_the_well()
    arrive_below(work)
    [n] = notice_asks(work)
    ask = work.asked[n]
    assert "attack" in work.before[n]  # the dice were rolled before the DM was asked
    assert "missed" in ask
    assert ask.index("notice") < ask.index("missed")
    assert telling.NO_ACTIONS in ask
    assert "strike at once" not in ask


def test_no_tell_before_the_blows_are_rolled():
    work = below_the_well()
    arrive_below(work)
    first_attack = [n for n, kinds in enumerate(work.before) if "attack" in kinds]
    assert first_attack, "no creature blow was rolled"
    told_before = work.asked[: first_attack[0]]
    assert not any("notice" in ask for ask in told_before)  # the arrival cutscene may come first


def test_when_the_brain_fails_the_plain_lines_tell_the_notice_then_the_blows():
    work = below_the_well()
    arrive_below(work)
    [plain] = [lines for lines in work.plains if any(line.endswith("A fight!") for line in lines)]
    assert plain[0] == "Nib and Gorp spot Nina. A fight!"
    assert any("misses" in line for line in plain[1:])  # the thieves' real turns: a walk up, then the misses


def test_the_settle_after_arrive_runs_no_creature_twice_and_tells_nothing_twice(monkeypatch):
    work = below_the_well()
    runs = []
    real_run = creatures.run
    monkeypatch.setattr(creatures, "run", lambda w, **kw: runs.append(1) or real_run(w, **kw))
    arrive_below(work)
    assert len(runs) == 1
    assert len(work.asked) == len(set(work.asked))
    assert work.game.figures[work.game.fight.current].side == "hero"


def test_the_settle_after_a_move_runs_no_creature_twice_and_tells_nothing_twice(monkeypatch):
    work = below_the_well()
    work.stage.travel("J26")
    work.stage.take()
    runs = []
    real_run = creatures.run
    monkeypatch.setattr(creatures, "run", lambda w, **kw: runs.append(1) or real_run(w, **kw))
    jobs.after_move(work, "nina")
    assert len(runs) == 1
    assert len(notice_asks(work)) == 1
    assert len(work.asked) == len(set(work.asked))
    turns = [e["who"] for e in work.stage.events if e.get("cue") == "turn"]
    creature_turns = [who for who in turns if work.game.figures[who].side != "hero"]
    assert len(creature_turns) == len(set(creature_turns))


def test_a_fight_that_ends_inside_the_first_run_still_gets_its_aftermath(monkeypatch):
    work = below_the_well()
    away = (0, 0)  # no way out there: the plain line says "the way out"
    monkeypatch.setattr(creatures.tactics, "plan", lambda game, content, cid: [("flee", None, away)])
    monkeypatch.setattr(work.stage, "flee", lambda cid, *more: _gone(work, cid))
    arrive_below(work)
    assert work.game.fight is None
    [n] = notice_asks(work)
    assert any("The fight is over" in ask for ask in work.asked[n + 1 :])


def test_a_fight_that_ends_inside_the_first_run_tells_its_blows_while_the_fight_is_on(monkeypatch):
    # review 2026-11-15: the one tell came after the fight was closed, so the lint ran with no fight and let
    # "Nina is down" through for a Nina who stood
    work = below_the_well()
    monkeypatch.setattr(creatures.tactics, "plan", lambda game, content, cid: [("flee", None, (0, 0))])
    monkeypatch.setattr(work.stage, "flee", lambda cid, *more: _gone(work, cid))
    arrive_below(work)
    [n] = notice_asks(work)
    assert work.fighting[n]
    assert "The fight is over" not in work.asked[n]


def _gone(work, cid):
    work.game.figures[cid].zone = "thimblewick"


# The initiative, then Nib's claws hit Nina (at 1 HP) for 1, then natural 1s: Nina is down, Roman stands.
NINA_DOWNED = (*THIEVES_FAST, 18, 1, *([1] * 40))


def test_a_hero_downed_in_the_first_run_is_told_after_the_notice_and_the_blow():
    # review 2026-11-15: the passed turn's line "Nina is down, knocked silly, and misses the turn." was published
    # by the stagehand before the one tell, so the screen said Nina was down before it said the fight began
    work = below_the_well()
    work.stage.rng.rolls[:] = NINA_DOWNED
    work.game.figures["nina"].hp = 1
    arrive_below(work)
    assert work.game.figures["nina"].down and work.game.fight is not None
    [n] = notice_asks(work)
    assert not any("misses the turn" in line for line in work.lines_before[n])
    plain = work.plains[n]
    passed = "Nina is down, knocked silly, and misses the turn."
    assert plain[0] == "Nib and Gorp spot Nina. A fight!"
    assert plain.index("Nib hits Nina.") < plain.index(passed)
    ask = work.asked[n]
    assert ask.index("hit Nina") < ask.index("Nina is down and misses the turn.")


def test_the_rematch_is_told_as_before_with_no_creature_turn():
    work = lost_on_well_lane()
    work.stage.travel("J26")
    jobs.arrive(work)
    [ask] = [a for a in work.asked if "notice" in a]
    assert "ready for them this time" in ask
    assert "missed" not in ask and " hit " not in ask
    assert work.game.figures[work.game.fight.current].side == "hero"


def test_a_group_that_talks_speaks_first_and_starts_no_fight():
    work = Work(real_game())
    jobs._noticed(work, "grand-pie")
    [ask] = work.asked
    assert "Let them speak first" in ask
    assert work.game.fight is None
    assert "grand-pie" in work.game.noticed
