"""The spells audit's faults, by the SRD 5.2.1: a tiefling's spells, Magic Weapon cast again, Longstrider's touch,
Aid on a hero who is down, the savant and book picks. Real content: Well Lane, Nib at K23, Gorp at M24."""

from game.rules import spellbook
from game.rules.attack import resolve
from tests.rules.boards import Dice
from tests.rules.test_casting import at_level
from tests.table.real_world import real_content, real_game


def test_a_tiefling_paladin_knows_thaumaturgy_and_fire_bolt_and_no_spell_called_1():
    game = real_game({"vex-brimbuckle": "L23", "nina": "J23"})
    sheet = at_level(game, "vex-brimbuckle", 1)
    known = [k.id for k in spellbook.known(real_content(), sheet)]
    assert "1" not in known
    assert sorted(k for k in known if spellbook.spell(real_content(), k).get("level") == 0) == [
        "fire-bolt",
        "thaumaturgy",
    ]


def _caster(game, hero: str, level: int, *spells: str) -> dict:
    from game.rules.sheets import refresh

    sheet = at_level(game, hero, level)
    for sid in spells:
        sheet["spells"]["prepared"] = [*sheet["spells"]["prepared"], sid]
        if "book" in sheet["spells"]:
            sheet["spells"]["book"] = [*sheet["spells"]["book"], sid]
    refresh(game, real_content(), game.figures[hero])
    return sheet


def test_longstrider_cast_higher_touches_each_creature_it_reaches():
    """Longstrider: Range Touch; one more creature for each slot level above 1, each one touched."""
    game = real_game({"nina": "B2", "roman": "L23", "dottie-ironmuffin": "C2"})
    _caster(game, "nina", 3)
    far = resolve(game, real_content(), "nina", "nina", "longstrider", Dice(), slot=2, targets=["nina", "roman"])
    assert far == "Roman is too far for the touch of the longstrider."
    resolve(game, real_content(), "nina", "nina", "longstrider", Dice(), slot=2)
    assert [e["spell"] for e in game.figures["dottie-ironmuffin"].effects] == ["longstrider"]
    assert game.figures["roman"].effects == []


def test_magic_weapon_cast_again_ends_the_first():
    game = real_game({"roman": "I19", "dottie-ironmuffin": "I20", "vex-brimbuckle": "J19"})
    _caster(game, "roman", 3, "magic-weapon")
    resolve(game, real_content(), "roman", "dottie-ironmuffin", "magic-weapon", Dice())
    resolve(game, real_content(), "roman", "vex-brimbuckle", "magic-weapon", Dice())
    assert game.figures["dottie-ironmuffin"].effects == []
    assert [e["spell"] for e in game.figures["vex-brimbuckle"].effects] == ["magic-weapon"]


def test_a_thrown_javelin_hit_opens_the_smite_window():
    """Divine Smite follows a hit with a Melee weapon: a javelin is one, thrown or not."""
    from game.rules import features
    from game.rules.sheets import refresh
    from game.state.model import Fight

    game = real_game({"vex-brimbuckle": "I19", "nina": "B2"})
    game.fight = Fight(order=["vex-brimbuckle", "nina", "nib", "gorp"], move_left=6)
    sheet = features.own(game, real_content(), "vex-brimbuckle")
    sheet["level"], sheet["features"] = 2, [*sheet["features"], "paladins-smite"]
    vex = game.figures["vex-brimbuckle"]
    vex.pack.append(vex.holds.pop("left"))
    refresh(game, real_content(), vex)
    game.figures["nib"].hp = game.figures["nib"].max_hp = 40
    hit = resolve(game, real_content(), "vex-brimbuckle", "nib", "javelin-thrown", Dice(15, 3, 3))
    assert hit["hit"] and game.fight.smite == {"target": "nib", "crit": False}


def test_aid_on_a_hero_who_is_down_gets_her_up():
    game = real_game({"sister-marigold-sunbeam": "I19", "dottie-ironmuffin": "I20", "roman": "J19"})
    sheet = _caster(game, "sister-marigold-sunbeam", 3, "aid")
    assert "aid" in sheet["spells"]["prepared"]
    dottie = game.figures["dottie-ironmuffin"]
    dottie.hp, dottie.down = 0, True
    result = resolve(game, real_content(), "sister-marigold-sunbeam", "dottie-ironmuffin", "aid", Dice())
    assert dottie.hp == 5 and not dottie.down and ("heal", "dottie-ironmuffin") in result["events"]


def test_a_wizard_may_not_take_one_spell_as_savant_and_as_a_book_pick():
    from game.rules import levels, picks

    game = real_game({"roman": "I19", "nina": "B2"})
    sheet = at_level(game, "roman", 2)
    levels.level_up(sheet, real_content())
    answer = {"savant": ["scorching-ray", "shatter"], "book": ["scorching-ray", "shatter"], "prepared": ["shatter"]}
    why = picks.answer(sheet, real_content(), answer)
    assert why == "Scorching Ray is both a savant pick and a spellbook pick: choose another for one of them."


def test_blur_gives_no_disadvantage_to_an_attacker_whose_blindsight_reaches():
    """Blur: "An attacker is immune to this effect if it perceives you with Blindsight" (a gelatinous cube, 12)."""
    from game.state.model import Fight

    game = real_game({"roman": "L23", "nina": "B2"})
    game.fight = Fight(order=["nib", "roman", "nina", "gorp"], move_left=6)
    game.figures["roman"].effects = [{"spell": "blur", "name": "Blur", "by": "roman", "kind": "blur"}]
    nib = game.figures["nib"]
    game.figures["gorp"].cell = (40, 30)  # no pack tactics
    blind = resolve(game, real_content(), "nib", "roman", "claws", Dice(15, 3, 3))
    assert blind["roll"]["rolls"] == [15, 3]
    nib.kind = "gelatinous-cube"
    game.fight.action_used = False
    sees = resolve(game, real_content(), "nib", "roman", "claws", Dice(15, 3))
    assert sees["roll"]["rolls"] == [15] and not any("Blur" in n for n in sees["notes"])
