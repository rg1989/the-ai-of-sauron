"""Heroes first in a rematch, with the real content (the owner, 2026-11-15: "Yes, heroes first"). The party lost
the pie fight on Well Lane, Nib and Gorp ran off down the well, the party came round at half health and followed
them; at the foot of the ladder the thieves noticed the party, struck first, and Nina went down before she could act.
Now the party that lost gets the first move against the same foes, and the DM is told so.
"""

from game.state.model import Fight
from game.table import creatures, jobs, telling
from game.table.stagehand import Stagehand
from tests.rules.boards import Dice
from tests.table.real_world import kinds_of, real_content, real_game

# The four initiative dice of the rematch (roman, nina, nib, gorp): by the dice the thieves would go first. Any
# other roll before a hero acts (a creature's blow) runs the dice out and fails loudly.
THIEVES_FAST = (1, 1, 20, 20)


class Work:
    """The part of a director Work the jobs use, with what the DM was asked kept in `asked`."""

    def __init__(self, game):
        self.content = real_content()
        self.stage = Stagehand(game, self.content, Dice(*THIEVES_FAST))
        self.asked: list[str] = []
        self.plain: list[str] = []

    @property
    def game(self):
        return self.stage.game

    def publish(self):
        pass

    def busy(self, reason, why=None):
        pass

    def tell(self, ask, plain=()):
        self.asked.append(ask)
        self.plain += list(plain)

    def clear_end_pending(self):
        pass

    def take_end_pending(self):
        return False


def lost_on_well_lane() -> Work:
    game = real_game()
    game.fight = Fight(order=["roman", "nib", "nina", "gorp"], move_left=6)
    for hero in ("roman", "nina"):
        game.figures[hero].hp, game.figures[hero].down = 0, True
    work = Work(game)
    creatures.close_fight(work)
    work.stage.take()
    work.asked.clear()
    return work


def down_the_well(work: Work) -> list[dict]:
    work.stage.travel("J26")
    jobs.arrive(work)
    return work.stage.take()


def test_the_thieves_that_beat_the_party_are_on_the_record_and_wait_below():
    work = lost_on_well_lane()
    assert sorted(work.game.bested_by) == ["gorp", "nib"]
    assert {work.game.figures[k].zone for k in ("nib", "gorp")} == {"underburrow"}


def test_down_the_well_the_heroes_move_first_against_the_same_thieves():
    work = lost_on_well_lane()
    down_the_well(work)
    battle = work.game.fight
    assert battle is not None and sorted(battle.order) == ["gorp", "nib", "nina", "roman"]
    assert sorted(battle.order[:2]) == ["nina", "roman"]
    assert work.game.figures[battle.current].side == "hero"
    assert work.game.bested_by == []


def test_no_creature_turn_runs_before_a_hero_has_acted():
    work = lost_on_well_lane()
    health = {h: work.game.figures[h].hp for h in ("roman", "nina")}
    events = down_the_well(work)
    after_start = kinds_of(events)[kinds_of(events).index("turn") :]
    assert "attack" not in after_start and "walk" not in after_start
    assert {h: work.game.figures[h].hp for h in ("roman", "nina")} == health
    turns = [e["who"] for e in events if e.get("cue") == "turn"]
    assert turns == [work.game.fight.current]


def test_the_dm_is_told_the_heroes_are_ready_and_not_that_the_thieves_strike_at_once():
    work = lost_on_well_lane()
    down_the_well(work)
    [ask] = [a for a in work.asked if "notice" in a]
    assert "strike at once" not in ask
    assert "ready for them this time" in ask
    assert work.game.figures[work.game.fight.current].name in ask
    assert telling.NO_ACTIONS in ask
    assert not any("A fight!" in line for line in work.plain)
    assert any("ready" in line for line in work.plain)


def test_a_rematch_the_dm_starts_puts_the_heroes_first_too():
    from game.dm.acts import fight as fight_act

    work = lost_on_well_lane()
    work.stage.travel("J26")
    work.stage.take()
    fight_act.apply(work.stage, {"with": ["nib", "gorp"]}, None)
    assert sorted(work.game.fight.order[:2]) == ["nina", "roman"]


def test_a_rematch_a_hero_opens_with_a_blow_puts_that_hero_first_of_all():
    work = lost_on_well_lane()
    work.stage.travel("J26")
    work.stage.take()
    work.stage.start_fight(["nib", "gorp"], opener="nina")
    assert work.game.fight.order[:2] == ["nina", "roman"]
