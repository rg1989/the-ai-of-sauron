"""The table's difficulty (docs/SPEC.md section 5a): one number added to a foe's to-hit and to a foe's AC at the
moment of a roll. story -5, easy -2, standard 0, hard +2. Heroes, friends and neutrals keep their numbers; a spell
that always hits and a heal are not changed. The dice, the damage and the health never change."""

import pytest

from game.rules import difficulty
from game.rules.attack import resolve
from game.state.model import Attack
from tests.rules.boards import STAFF, Dice, content, figure, game, zone

FIELD = ["................"] * 5
MISSILE = Attack(
    id="magic-missile", name="magic missile", to_hit=0, damage="3d4+3", range=24, kind="spell", use="spell",
    roll="auto", uses=2,
)  # fmt: skip
WORD = Attack(
    id="healing-word", name="healing word", to_hit=0, damage="2d4+3", range=12, kind="spell", use="spell",
    roll="heal", uses=2,
)  # fmt: skip


def board(*figures, level="standard"):
    g = game(list(figures))
    g.difficulty = level
    return g, content(zone(FIELD))


def test_the_levels_in_order_with_their_numbers_names_and_lines():
    assert [lv.id for lv in difficulty.LEVELS] == ["story", "easy", "standard", "hard"]
    assert [lv.shift for lv in difficulty.LEVELS] == [-5, -2, 0, 2]
    assert [lv.name for lv in difficulty.LEVELS] == ["Story", "Easy", "Standard", "Hard"]
    assert difficulty.about("story") == "Foes are easy to hit and seldom hit you."
    assert difficulty.about("easy") == "Foes are a little easier than written."
    assert difficulty.about("standard") == "The foes as the book has them."
    assert difficulty.about("hard") == "Foes are harder to hit and hit more often."


def test_the_snapshot_block_names_the_level_and_every_level():
    g, _ = board(level="easy")
    block = difficulty.block(g)
    assert block["level"] == "easy"
    assert block["levels"][0] == {"id": "story", "name": "Story", "about": "Foes are easy to hit and seldom hit you."}
    assert [lv["id"] for lv in block["levels"]] == ["story", "easy", "standard", "hard"]


@pytest.mark.parametrize(
    ("level", "ac", "to_hit"), [("story", 7, -1), ("easy", 10, 2), ("standard", 12, 4), ("hard", 14, 6)]
)
def test_the_level_moves_a_foes_ac_and_to_hit(level, ac, to_hit):
    nib = figure("nib", "C2", side="foe")
    g, _ = board(nib, level=level)
    assert difficulty.ac(g, nib) == ac
    assert difficulty.to_hit(g, nib, nib.attacks[0]) == to_hit
    assert nib.ac == 12 and nib.attacks[0].to_hit == 4  # the figure keeps the numbers as written


def test_heroes_friends_and_neutrals_keep_their_numbers_at_every_level():
    roman = figure("roman", "B2")
    folio = figure("folio", "B3", side="friend")
    maple = figure("maple", "B4", side="neutral")
    for level in ("story", "easy", "hard"):
        g, _ = board(roman, folio, maple, level=level)
        for fig in (roman, folio, maple):
            assert difficulty.ac(g, fig) == 12
            assert difficulty.to_hit(g, fig, fig.attacks[0]) == fig.attacks[0].to_hit


def test_an_unknown_level_is_not_a_level():
    assert difficulty.known("story") and not difficulty.known("nightmare")


def test_a_hero_hits_a_foe_against_its_ac_after_the_level():
    g, c = board(figure("roman", "B2"), figure("nib", "C2", side="foe"), level="story")
    out = resolve(g, c, "roman", "nib", "staff", Dice(2, 4))  # 2 + 5 = 7 hits AC 12 - 5
    assert out["hit"] is True
    assert out["roll"]["target_ac"] == 7 and out["roll"]["bonus"] == 5


def test_at_hard_the_same_die_misses():
    g, c = board(figure("roman", "B2"), figure("nib", "C2", side="foe"), level="hard")
    out = resolve(g, c, "roman", "nib", "staff", Dice(8))  # 8 + 5 = 13 misses AC 12 + 2
    assert out["hit"] is False and out["roll"]["target_ac"] == 14


def test_a_foe_attacks_a_hero_with_its_to_hit_after_the_level_against_the_heros_own_ac():
    g, c = board(figure("roman", "B2"), figure("nib", "C2", side="foe"), level="story")
    out = resolve(g, c, "nib", "roman", "claws", Dice(12))  # 12 + 4 - 5 = 11 misses AC 12
    assert out["hit"] is False
    assert out["roll"]["bonus"] == -1 and out["roll"]["target_ac"] == 12 and out["roll"]["total"] == 11


def test_the_companion_keeps_its_to_hit_and_a_foe_against_it_gets_the_level():
    folio = figure("folio", "B2", side="friend", attacks=[STAFF])
    g, c = board(folio, figure("nib", "C2", side="foe"), level="easy")
    out = resolve(g, c, "folio", "nib", "staff", Dice(5, 1))
    assert out["roll"]["bonus"] == 5 and out["roll"]["target_ac"] == 10
    back = resolve(g, c, "nib", "folio", "claws", Dice(5))
    assert back["roll"]["bonus"] == 2 and back["roll"]["target_ac"] == 12


def test_a_neutral_turned_foe_by_a_fight_gets_the_level_at_the_roll():
    maple = figure("maple", "C2", side="neutral")
    g, c = board(figure("roman", "B2"), maple, level="story")
    maple.side = "foe"  # what a fight does to a neutral it takes in (game/rules/fight.py)
    out = resolve(g, c, "roman", "maple", "staff", Dice(2, 1))
    assert out["roll"]["target_ac"] == 7


def test_a_spell_that_always_hits_is_not_changed():
    roman = figure("roman", "A1", attacks=[STAFF, MISSILE])
    for level in ("story", "hard"):
        nib = figure("nib", "J1", side="foe", hp=20, max_hp=20)
        g, c = board(roman, nib, level=level)
        roman.used = {}
        out = resolve(g, c, "roman", "nib", "magic-missile", Dice(2, 3, 4))
        assert out["hit"] is True and out["damage"] == 12 and nib.hp == 8


def test_a_heal_is_not_changed():
    for level in ("story", "hard"):
        nina = figure("nina", "B1", attacks=[STAFF, WORD], hp=2, max_hp=20)
        g, c = board(nina, figure("nib", "J1", side="foe"), level=level)
        out = resolve(g, c, "nina", "nina", "healing-word", Dice(1, 2))
        assert out["healed"] == 6 and nina.hp == 8


def test_the_damage_dice_are_the_same_at_every_level():
    for level in ("story", "standard", "hard"):
        g, c = board(figure("roman", "B2"), figure("nib", "C2", side="foe", hp=30, max_hp=30), level=level)
        out = resolve(g, c, "roman", "nib", "staff", Dice(19, 4))
        assert out["damage"] == 7, level
