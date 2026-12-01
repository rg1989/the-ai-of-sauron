"""Who may attack whom: only the party against the foes. A neutral figure is nobody's foe until a fight makes it
one; a person (not a creature of the catalogue) at 0 HP is knocked silly like a hero, never caught."""

from game.rules import fight
from game.rules.attack import resolve
from game.rules.catch import catch
from tests.rules.boards import Dice, content, figure, game, pies, zone

FIELD = ["......"] * 4


def board(*figures):
    return game(list(figures)), content(zone(FIELD))


def folio():
    return figure("folio", "A2", side="friend", kind="book", follows="party")


def maple(**kw):
    return figure("maple", "B1", side="neutral", kind="person", hp=2, max_hp=2, holds=pies(), **kw)


def test_a_hero_does_not_attack_the_companion_or_another_hero():
    g, c = board(figure("roman", "A1"), folio(), figure("nina", "B2"))
    assert resolve(g, c, "roman", "folio", "staff", Dice(15, 8)) == "Folio is on Roman's side."
    assert resolve(g, c, "roman", "nina", "staff", Dice(15, 8)) == "Nina is on Roman's side."
    assert g.figures["folio"].hp == 10 and g.figures["folio"].status == "here"
    assert g.figures["nina"].hp == 10
    assert g.pages == []


def test_a_creature_does_not_attack_its_own_side():
    g, c = board(figure("gorp", "A1", side="foe"), figure("nib", "B1", side="foe"))
    assert resolve(g, c, "gorp", "nib", "claws", Dice(15, 4)) == "Nib is on Gorp's side."


def test_a_neutral_figure_is_nobodys_foe_outside_a_fight():
    g, c = board(figure("roman", "A1"), maple())
    assert resolve(g, c, "roman", "maple", "staff", Dice(15, 8)) == "Maple is not Roman's foe."
    assert g.figures["maple"].hp == 2 and g.ground == []


def test_a_person_at_zero_hp_is_knocked_silly_not_caught():
    g, c = board(figure("roman", "A1"), maple())
    fight.start(g, c, ["maple"], Dice(10, 5), opener="roman")
    out = resolve(g, c, "roman", "maple", "staff", Dice(15, 8))
    assert out["events"] == [("hit", "maple"), ("down", "maple")]
    person = g.figures["maple"]
    assert person.status == "here" and person.down is True and person.hp == 0
    assert len(person.holds) == 2 and g.ground == []
    assert g.pages == []
    assert fight.foes_left(g) == []


def test_a_person_hurt_but_standing_drops_nothing():
    tough = maple()
    tough.hp = tough.max_hp = 20
    g, c = board(figure("roman", "A1"), tough)
    fight.start(g, c, ["maple"], Dice(10, 5), opener="roman")
    assert resolve(g, c, "roman", "maple", "staff", Dice(15, 4))["events"] == [("hit", "maple")]
    assert len(tough.holds) == 2


def test_a_person_knocked_silly_comes_round_when_the_fight_ends():
    g, c = board(figure("roman", "A1"), maple())
    fight.start(g, c, ["maple"], Dice(10, 5), opener="roman")
    resolve(g, c, "roman", "maple", "staff", Dice(15, 8))
    fight.finish(g)
    assert g.figures["maple"].hp == 1 and g.figures["maple"].down is False


def test_only_a_creature_of_the_catalogue_off_the_party_side_can_be_caught():
    snikk = figure("snikk", "C3", side="neutral", kind="kobold")
    g, c = board(figure("roman", "A1"), folio(), maple(), snikk)
    assert catch(g, c, "roman") == "Roman cannot be caught."
    assert catch(g, c, "folio") == "Folio cannot be caught."
    assert catch(g, c, "maple") == "Maple cannot be caught."
    assert g.figures["folio"].status == "here" and g.figures["maple"].status == "here"
    assert g.pages == [] and g.ground == []
    assert catch(g, c, "snikk") == [("caught", "snikk")]
    assert g.pages == ["kobold"]
