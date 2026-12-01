"""A party that lost a fight gets the first move when the same foes fight it again (the owner, 2026-11-15: "Yes,
heroes first"). After a lost pie fight the party went down the well at half health; the two thieves noticed it,
struck first and put Nina down before she could act.

Game.bested_by keeps the foes that beat the party: fight.finish writes it when the party is beaten, fight.start
reads it (every hero before every foe, `first` ignored, an opener still first of all) and uses it up.
"""

from game.rules import fight
from tests.rules.boards import Dice
from tests.rules.test_fight import table

# roman 2, nina 3, nib 21, gorp 20: by initiative the thieves would go first
THIEVES_FAST = (1, 1, 19, 18)


def lose(g) -> None:
    for hero in ("roman", "nina"):
        g.figures[hero].hp, g.figures[hero].down = 0, True
    fight.finish(g)


def test_a_lost_fight_writes_down_the_foes_that_beat_the_party():
    g, c = table()
    fight.start(g, c, ["nib", "gorp"], Dice(5, 17, 10, 2))
    lose(g)
    assert sorted(g.bested_by) == ["gorp", "nib"]


def test_a_caught_or_gone_foe_is_not_written_down():
    from tests.rules.boards import figure

    g, c = table(figure("snikk", "H3", side="foe", init=2), figure("tib", "H4", side="foe", init=2))
    fight.start(g, c, ["nib", "snikk", "tib"], Dice(5, 17, 10, 2, 3))
    g.figures["snikk"].status = "caught"
    g.figures["tib"].status = "gone"
    lose(g)
    assert g.bested_by == ["nib"]


def test_a_won_fight_writes_nothing_and_leaves_the_record_as_it_was():
    g, c = table()
    g.bested_by = ["gorp"]
    fight.start(g, c, ["nib"], Dice(5, 17, 10))
    g.figures["nib"].status = "caught"
    fight.finish(g)
    assert g.bested_by == ["gorp"]


def test_a_rematch_puts_every_hero_before_every_foe_whoever_saw_whom():
    g, c = table()
    g.bested_by = ["nib", "gorp"]
    fight.start(g, c, ["nib", "gorp"], Dice(*THIEVES_FAST), first=("nib", "gorp"))
    assert g.fight.order == ["nina", "roman", "nib", "gorp"]
    assert g.fight.current == "nina"


def test_one_foe_of_the_record_makes_the_whole_fight_a_rematch():
    g, c = table()
    g.bested_by = ["gorp"]
    fight.start(g, c, ["nib", "gorp"], Dice(*THIEVES_FAST), first=("nib",))
    assert g.fight.order == ["nina", "roman", "nib", "gorp"]


def test_in_a_rematch_the_opener_still_goes_first_of_all():
    g, c = table()
    g.bested_by = ["nib", "gorp"]
    fight.start(g, c, ["nib", "gorp"], Dice(*THIEVES_FAST), opener="roman")
    assert g.fight.order == ["roman", "nina", "nib", "gorp"]


def test_the_record_is_used_up_at_the_start_and_written_again_by_a_second_loss():
    g, c = table()
    g.bested_by = ["nib", "gorp"]
    fight.start(g, c, ["nib"], Dice(*THIEVES_FAST[:3]))
    assert g.bested_by == ["gorp"]
    lose(g)
    assert sorted(g.bested_by) == ["gorp", "nib"]
    for hero in ("roman", "nina"):
        g.figures[hero].hp = 5
    fight.start(g, c, ["nib", "gorp"], Dice(*THIEVES_FAST), first=("nib", "gorp"))
    assert g.fight.order == ["nina", "roman", "nib", "gorp"]
    assert g.bested_by == []


def test_a_fight_against_other_foes_is_not_a_rematch():
    g, c = table()
    g.bested_by = ["gorp"]
    fight.start(g, c, ["nib"], Dice(*THIEVES_FAST[:3]), first=("nib",))
    assert g.fight.order == ["nib", "nina", "roman"]
    assert g.bested_by == ["gorp"]


def test_rematch_tells_whether_a_foe_of_the_record_is_named():
    g, _ = table()
    g.bested_by = ["gorp"]
    assert fight.rematch(g, ["nib", "gorp"])
    assert not fight.rematch(g, ["nib"])
