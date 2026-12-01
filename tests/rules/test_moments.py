"""Every change is told the moment it is made (`on_event`), so the caller can take the snapshot of each beat: a
caught creature still stands beside its dropped pies for the hit and the drops, and leaves at its catch."""

from game.rules import fight, tactics
from game.rules.attack import resolve
from game.rules.catch import catch
from tests.rules.boards import Dice, cell, content, figure, game, pies, zone

FIELD = ["............"] * 5


def board(*figures):
    return game(list(figures)), content(zone(FIELD))


def watcher(g, fig):
    """A hook that writes down, at each event, what the board looks like then."""
    seen = []

    def note(event):
        seen.append((event, fig.hp, sorted(fig.holds), fig.status, [x.id for x in g.ground]))

    return seen, note


def test_each_change_of_a_catch_by_damage_is_told_as_it_is_made():
    nib = figure("nib", "C2", side="foe", holds=pies(), hp=5, max_hp=5)
    g, c = board(figure("roman", "B2"), nib)
    seen, note = watcher(g, nib)
    out = resolve(g, c, "roman", "nib", "staff", Dice(15, 4), on_event=note)
    assert seen == [
        (("hit", "nib"), 0, ["left", "right"], "here", []),
        (("drop", "g1"), 0, ["left"], "here", ["g1"]),
        (("drop", "g2"), 0, [], "here", ["g1", "g2"]),
        (("caught", "nib"), 0, [], "caught", ["g1", "g2"]),
    ]
    assert [event for event, *_ in seen] == out["events"]


def test_the_closing_step_is_told_before_the_blow():
    roman = figure("roman", "A2", speed=6)
    g, c = board(roman, figure("nib", "E2", side="foe"))
    fight.start(g, c, ["nib"], Dice(10, 10), opener="roman")
    seen = []
    resolve(g, c, "roman", "nib", "staff", Dice(15, 4), on_event=lambda e: seen.append((e[0], roman.cell)))
    assert seen == [("step", cell("D2")), ("hit", cell("D2"))]


def test_a_miss_and_a_hero_going_down_are_told():
    roman = figure("roman", "B2", hp=3)
    g, c = board(roman, figure("nib", "C2", side="foe"))
    seen = []
    resolve(g, c, "nib", "roman", "claws", Dice(2), on_event=seen.append)
    assert seen == [("miss", "roman")]
    seen.clear()
    resolve(g, c, "nib", "roman", "claws", Dice(15, 4), on_event=lambda e: seen.append((e, roman.down)))
    assert seen == [(("hit", "roman"), False), (("down", "roman"), True)]


def test_a_refused_attack_tells_nothing():
    g, c = board(figure("roman", "A2"), figure("nib", "E2", side="foe"))
    seen = []
    assert resolve(g, c, "roman", "nib", "staff", Dice(15, 4), on_event=seen.append) == "Nib is out of reach."
    assert seen == []


def test_a_catch_by_kindness_tells_each_drop_then_the_catch():
    nib = figure("nib", "C2", side="foe", holds=pies())
    g, c = board(figure("roman", "B2"), nib)
    seen, note = watcher(g, nib)
    assert catch(g, c, "nib", on_event=note) == [("drop", "g1"), ("drop", "g2"), ("caught", "nib")]
    assert [(event, status) for event, _, _, status, _ in seen] == [
        (("drop", "g1"), "here"),
        (("drop", "g2"), "here"),
        (("caught", "nib"), "caught"),
    ]


def test_a_creature_turn_tells_its_walk_then_its_blow():
    roman = figure("roman", "A1")
    gorp = figure("gorp", "F1", side="foe")
    g, c = board(roman, gorp)
    fight.start(g, c, ["gorp"], Dice(1, 20))
    seen = []
    tactics.run(g, c, "gorp", Dice(15, 3), on_event=lambda e: seen.append((e[0], gorp.cell, roman.hp)))
    assert seen == [("walk", cell("B1"), 10), ("hit", cell("B1"), 5)]
