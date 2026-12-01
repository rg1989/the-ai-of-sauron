"""Spells, lightly (docs/integration.md section 9): a spell that always hits, a heal, and uses a day."""

from game.rules import fight
from game.rules.attack import resolve
from game.state.model import Attack
from tests.rules.boards import STAFF, Dice, content, figure, game, pies, zone

FIELD = ["................................"] * 5
MISSILE = Attack(
    id="magic-missile", name="magic missile", to_hit=0, damage="3d4+3", range=24, kind="spell", use="spell",
    roll="auto", uses=2,
)  # fmt: skip
WORD = Attack(
    id="healing-word", name="healing word", to_hit=0, damage="2d4+3", range=12, kind="spell", use="spell",
    roll="heal", uses=2,
)  # fmt: skip


def board(*figures):
    return game(list(figures)), content(zone(FIELD))


def wizard(at="A1", **kw):
    return figure("roman", at, **{"attacks": [STAFF, MISSILE], "hp": 8, "max_hp": 8, **kw})


def bard(at="B1", **kw):
    return figure("nina", at, **{"attacks": [STAFF, WORD], "hp": 9, "max_hp": 9, **kw})


def test_magic_missile_always_hits_and_rolls_only_its_damage():
    g, c = board(wizard(), figure("nib", "J1", side="foe", hp=20, max_hp=20, holds=pies()))
    out = resolve(g, c, "roman", "nib", "magic-missile", Dice(2, 3, 4))
    assert out["hit"] is True and out["crit"] is False
    assert out["damage"] == 12
    assert out["roll"]["rolls"] == [] and out["roll"]["damage"]["rolls"] == [2, 3, 4]
    assert g.figures["nib"].hp == 8
    assert out["events"] == [("hit", "nib"), ("drop", "g1")]


def test_magic_missile_needs_range():
    g, c = board(wizard(), figure("nib", "Z5", side="foe"))
    g.figures["roman"].cell = (0, 0)
    g.figures["nib"].cell = (30, 0)
    assert (
        resolve(g, c, "roman", "nib", "magic-missile", Dice())
        == "Nib is out of range of the magic missile (30 squares)."
    )


def test_each_cast_counts_and_a_spent_spell_is_refused():
    g, c = board(wizard(), figure("nib", "J1", side="foe", hp=40, max_hp=40))
    resolve(g, c, "roman", "nib", "magic-missile", Dice(1, 1, 1))
    resolve(g, c, "roman", "nib", "magic-missile", Dice(1, 1, 1))
    assert g.figures["roman"].used == {"magic-missile": 2}
    assert resolve(g, c, "roman", "nib", "magic-missile", Dice()) == "Roman has no magic missile left."
    assert g.figures["nib"].hp == 28


def test_an_attack_at_will_is_never_counted():
    g, c = board(wizard(), figure("nib", "B1", side="foe", hp=40, max_hp=40))
    resolve(g, c, "roman", "nib", "staff", Dice(15, 4))
    assert g.figures["roman"].used == {}


def test_healing_word_restores_hp_up_to_the_maximum():
    g, c = board(wizard(hp=3), bard())
    out = resolve(g, c, "nina", "roman", "healing-word", Dice(4, 4))
    assert g.figures["roman"].hp == 8
    assert out["healed"] == 5 and out["roll"]["damage"]["total"] == 11
    assert out["events"] == [("heal", "roman")]
    assert g.figures["nina"].used == {"healing-word": 1}


def test_healing_word_wakes_a_down_hero():
    g, c = board(wizard(hp=0, down=True), bard())
    resolve(g, c, "nina", "roman", "healing-word", Dice(1, 1))
    roman = g.figures["roman"]
    assert roman.down is False and roman.hp == 5


def test_a_heal_reaches_a_friend_and_the_caster_herself():
    g, c = board(bard(hp=2), figure("folio", "C1", side="friend", hp=3, max_hp=6))
    assert resolve(g, c, "nina", "folio", "healing-word", Dice(1, 1))["healed"] == 3
    assert resolve(g, c, "nina", "nina", "healing-word", Dice(1, 1))["healed"] == 5


def test_a_heal_is_refused_on_a_foe_on_someone_unhurt_and_out_of_range():
    g, c = board(wizard(), bard(), figure("nib", "C1", side="foe", hp=2, max_hp=5))
    assert resolve(g, c, "nina", "nib", "healing-word", Dice()) == "Nib is not on Nina's side."
    assert resolve(g, c, "nina", "roman", "healing-word", Dice()) == "Roman is not hurt."
    g.figures["roman"].hp = 2
    g.figures["roman"].cell = (20, 4)
    assert resolve(g, c, "nina", "roman", "healing-word", Dice()) == (
        "Roman is out of range of the healing word (19 squares)."
    )
    assert g.figures["nina"].used == {}


def test_in_a_fight_a_heal_is_the_action_of_the_healer_on_her_turn():
    g, c = board(wizard(hp=2), bard(), figure("nib", "J1", side="foe"))
    fight.start(g, c, ["nib"], Dice(10, 15, 5))
    assert g.fight.current == "nina"
    assert resolve(g, c, "roman", "nib", "magic-missile", Dice()) == "It is not Roman's turn."
    resolve(g, c, "nina", "roman", "healing-word", Dice(1, 1))
    assert g.fight.action_used is True
    assert resolve(g, c, "nina", "roman", "healing-word", Dice()) == "Nina has already used the action this turn."
