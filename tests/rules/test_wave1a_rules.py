"""Wave 1A rules bug-fix behaviour tests: zone doors, Magic Weapon, Ice Knife, Steady Aim, Slow/Frost, Smite,
disarm on give, Bardic Inspiration, spellbook.known, tactics filtering, quests._gone, Mage Armor body clothing."""

from dataclasses import replace

from game.content.model import Door
from game.rules import (
    attack,
    board,
    doors,
    features,
    fight,
    items,
    masteries,
    moves,
    quests,
    spell_effects,
    spell_left,
    spellbook,
    tactics,
    travel,
)
from game.rules.sheets import refresh
from game.state.model import Attack, Fight, Held
from tests.rules.boards import Dice, cell, content, door, figure, game, person, way, zone
from tests.table.real_world import real_content, real_game


def _fighting(heroes: dict, first: str, move: int = 6):
    g = real_game(heroes)
    g.fight = Fight(order=[first] + [h for h in heroes if h != first] + ["nib", "gorp"], move_left=move)
    return g, real_content()


# --- 5. Zone-scoped doors_open ----------------------------------------------------------------------------------


def test_opening_a_door_in_zone_a_does_not_open_or_unlock_same_cell_in_zone_b():
    za = zone(
        ["..+..", "....>"],
        zone_id="zone_a",
        doors=(door("door a", "C1"),),
        exits={"E2": way("zone_b", "To B", arrive="A2", at="E2")},
    )
    zb = zone(
        ["..+..", ">...."],
        zone_id="zone_b",
        doors=(Door(cells=(cell("C1"),), name="door b", lock=15, opens=True, key="b-key"),),
        exits={"A2": way("zone_a", "To A", arrive="E2", at="A2")},
    )
    hero = figure("roman", "B1", "hero", zone_id="zone_a")
    g = game([hero], zone_id="zone_a", zones_open=["zone_a", "zone_b"])
    c = content(za, zb)
    # Open C1 in zone_a
    board.open_on_the_way(g, za, [cell("B1"), cell("C1"), cell("D1")])
    assert cell("C1") in g.doors_open
    # While still in zone_a, zone_b's C1 must still be locked!
    assert cell("C1") in board.locked_cells(g, zb)
    # Travel to zone_b: C1 must NOT be open or unlocked in zone_b!
    placed = travel.party_travel(g, c, "E2")
    assert not isinstance(placed, str)
    assert g.zone == "zone_b"
    assert cell("C1") not in g.doors_open
    assert cell("C1") in board.locked_cells(g, zb)
    assert doors.why_not(g, c, zb, zb.doors[0]) != "Door b stands open already."
    # Travel back to zone_a: C1 in zone_a is still open!
    placed_back = travel.party_travel(g, c, "A2")
    assert not isinstance(placed_back, str)
    assert g.zone == "zone_a" and cell("C1") in g.doors_open


# --- 7. Magic Weapon weapon-only check --------------------------------------------------------------------------


def test_magic_weapon_refuses_non_weapons_and_picks_weapon_in_left_hand():
    g, c = _fighting({"roman": "I19", "dottie-ironmuffin": "I20"}, "roman")
    sheet = features.own(g, c, "roman")
    sheet["level"] = 3
    sheet["spells"]["book"] = [*sheet["spells"]["book"], "magic-weapon"]
    sheet["spells"]["prepared"] = [*sheet["spells"]["prepared"], "magic-weapon"]
    refresh(g, c, g.figures["roman"])

    dottie = g.figures["dottie-ironmuffin"]
    # Holding only a shield and a pie: not weapons!
    dottie.holds = {"right": Held("shield"), "left": Held("pie")}
    refused = attack.resolve(g, c, "roman", "dottie-ironmuffin", "magic-weapon")
    assert isinstance(refused, str) and "no weapon" in refused.lower()

    # Holding a torch and a key: not weapons!
    dottie.holds = {"right": Held("torch")}
    refused2 = attack.resolve(g, c, "roman", "dottie-ironmuffin", "magic-weapon")
    assert isinstance(refused2, str) and "no weapon" in refused2.lower()

    # Right hand shield, left hand dagger: targets the dagger, NOT the shield!
    dottie.holds = {"right": Held("shield"), "left": Held("dagger")}
    cast = attack.resolve(g, c, "roman", "dottie-ironmuffin", "magic-weapon")
    assert isinstance(cast, dict)
    assert dottie.effects[-1]["item"] == "dagger"


# --- 9a. Ice Knife neutral bystander check ----------------------------------------------------------------------


def test_ice_knife_refuses_when_burst_would_catch_neutral_bystander():
    g, c = _fighting({"roman": "I19", "nina": "B2"}, "roman")
    g.figures["nib"].hp = g.figures["nib"].max_hp = 30
    # Place neutral Maple right beside Nib (within burst area 1)
    g.figures["maple"].cell = (g.figures["nib"].cell[0] + 1, g.figures["nib"].cell[1])
    g.figures["maple"].side = "neutral"
    refused = attack.resolve(g, c, "roman", "nib", "ice-knife", Dice(15, 4, 3, 3, 2))
    assert isinstance(refused, str) and "maple" in refused.lower()


# --- 9d. Steady Aim with Slow / Ray of Frost --------------------------------------------------------------------


def test_steady_aim_allowed_when_slowed_without_moving_and_refused_after_moving_even_with_dash():
    g, c = _fighting({"tansy-tumbletoe": "L23", "nina": "J23"}, "tansy-tumbletoe")
    sheet = features.own(g, c, "tansy-tumbletoe")
    sheet["features"] = [*sheet["features"], "steady-aim"]
    refresh(g, c, g.figures["tansy-tumbletoe"])
    # Slow and Ray of Frost cut Tansy's speed before her turn begins
    g.fight.slowed["tansy-tumbletoe"] = "nib"
    g.fight.frosted["tansy-tumbletoe"] = "gorp"
    fight.begin_turn(g)
    assert g.fight.move_left == g.figures["tansy-tumbletoe"].speed - 4
    res = attack.resolve(g, c, "tansy-tumbletoe", "tansy-tumbletoe", "steady-aim")
    assert isinstance(res, dict) and g.fight.aimed

    # On a fresh turn: moving 1 square and then Dashing still blocks Steady Aim!
    g.fight.slowed.clear()
    g.fight.frosted.clear()
    fight.begin_turn(g)
    step = fight.step(g, c, "tansy-tumbletoe", "L22")
    assert not isinstance(step, str) and g.fight.moved
    moves.use(g, c, "tansy-tumbletoe", "dash", "tansy-tumbletoe")
    assert g.fight.move_left >= g.figures["tansy-tumbletoe"].speed
    refused = attack.resolve(g, c, "tansy-tumbletoe", "tansy-tumbletoe", "steady-aim")
    assert isinstance(refused, str) and "has moved" in refused


# --- 9e. Slow / Ray of Frost effective speed on Dash and flee ---------------------------------------------------


def test_slow_and_ray_of_frost_reduce_dash_and_flee_speed():
    g, c = _fighting({"roman": "I19", "nina": "B2"}, "roman")
    roman = g.figures["roman"]
    g.fight.slowed["roman"] = "nib"
    fight.begin_turn(g)
    assert masteries.speed_of(g, roman) == roman.speed - 2
    assert fight.dash_budget(g, "roman") == 2 * (roman.speed - 2)
    res = moves.use(g, c, "roman", "dash", "roman")
    assert isinstance(res, dict) and g.fight.move_left == 2 * (roman.speed - 2)

    # Flee budget in tactics is also reduced by Slow + Frosted
    z = zone([".........."], zone_id="yard")
    flee_rule = {"when": "hurt", "to": "J1", "exit": "J1", "then": {"zone": "other", "cell": "A1"}}
    hero = figure("roman", "A1", "hero", zone_id="yard")
    foe = figure("nib", "B1", "foe", zone_id="yard", hp=2, max_hp=10, speed=4)
    g2 = game([hero, foe], zone_id="yard")
    g2.fight = Fight(order=["nib", "roman"], move_left=0)
    g2.fight.slowed["nib"] = "roman"
    g2.fight.frosted["nib"] = "roman"
    c2 = content(z, people=[person("nib", "B1", "yard", flees=flee_rule)])
    # Speed 4 - 2 (slow) - 2 (frost) = 0 -> cannot flee!
    assert tactics._flee(g2, c2, z, foe) is None
    # With only Slow (speed 4 - 2 = 2 -> dash 4 squares: B1 -> F1)
    g2.fight.frosted.clear()
    planned = tactics._flee(g2, c2, z, foe)
    assert planned is not None and len(planned[1]) - 1 == 4


# --- 9g. Divine Smite window ------------------------------------------------------------------------------------


def test_divine_smite_not_opened_when_target_drops_and_clears_on_move_or_action():
    g, c = _fighting({"vex-brimbuckle": "K24", "nina": "B2"}, "vex-brimbuckle")
    sheet = features.own(g, c, "vex-brimbuckle")
    sheet["level"], sheet["features"] = 2, [*sheet["features"], "paladins-smite"]
    refresh(g, c, g.figures["vex-brimbuckle"])
    smite_atk = next(a for a in g.figures["vex-brimbuckle"].attacks if a.spell == "divine-smite")

    # Target drops on melee hit -> no smite window
    g.figures["nib"].hp = 1
    attack.resolve(g, c, "vex-brimbuckle", "nib", "longsword", Dice(15, 6, 6))
    assert g.figures["nib"].status == "caught"
    assert g.fight.smite == {}
    assert not spell_left.ready(g, c, g.figures["vex-brimbuckle"], smite_atk)

    # Standing target hit -> opens smite window, then walking clears it
    g.figures["gorp"].cell = cell("L24")
    g.figures["gorp"].hp = g.figures["gorp"].max_hp = 40
    g.fight.action_used = False
    attack.resolve(g, c, "vex-brimbuckle", "gorp", "longsword", Dice(15, 4, 4))
    assert g.fight.smite.get("target") == "gorp"
    assert spell_left.ready(g, c, g.figures["vex-brimbuckle"], smite_atk)
    fight.step(g, c, "vex-brimbuckle", "K23")
    assert g.fight.smite == {}


# --- 9h. items.give calls disarm.bare_handed --------------------------------------------------------------------


def test_items_give_disarms_npc_weapon_attack():
    axe = Attack(id="greataxe", name="greataxe", to_hit=5, damage="1d12+3", reach=1, kind="melee", use="blade")
    npc = figure("bartos", "A1", "neutral", attacks=[axe], holds={"right": Held("greataxe")})
    hero = figure("roman", "B1", "hero", holds={})
    g = game([hero, npc])
    res = items.give(g, "bartos", "roman", "right")
    assert isinstance(res, tuple)
    assert npc.attacks[0].id == "unarmed-strike"


# --- 9i. Bardic Inspiration refuses downed ally -----------------------------------------------------------------


def test_bardic_inspiration_refuses_downed_ally():
    g, c = _fighting({"nina": "J23", "roman": "L23"}, "nina")
    g.figures["roman"].down = True
    g.figures["roman"].hp = 0
    refused = attack.resolve(g, c, "nina", "roman", "bardic-inspiration")
    assert isinstance(refused, str) and "down" in refused.lower()


# --- 9j. spellbook.known replaces non-always with always --------------------------------------------------------


def test_spellbook_known_prefers_always_prepared_over_non_always_of_same_id():
    c = real_content()
    # Tiefling (infernal) gives fire-bolt as always=True via _species, AFTER _initiate (always=False)
    sheet = {
        "name": "Test",
        "class": "wizard",
        "species": "tiefling",
        "picks": {"legacy": "infernal"},
        "level": 1,
        "abilities": {"str": 10, "dex": 10, "con": 10, "int": 16, "wis": 10, "cha": 10},
        "features": [],
        "spells": {
            "cantrips": ["fire-bolt"],
            "prepared": [],
            "initiate": {"ability": "cha", "cantrips": ["fire-bolt"]},
        },
    }
    known = {k.id: k for k in spellbook.known(c, sheet)}
    assert known["fire-bolt"].always is True


# --- 9k. tactics skips heal and spent limited-use attacks -------------------------------------------------------


def test_tactics_skips_heal_and_spent_limited_use_attacks():
    z = zone(["....."])
    heal_atk = Attack(id="mend", name="mend", to_hit=0, damage="1d8", range=6, kind="spell", roll="heal")
    breath = Attack(id="breath", name="breath", to_hit=5, damage="2d6", reach=1, kind="melee", uses=1)
    claws = Attack(id="claws", name="claws", to_hit=4, damage="1d4+2", reach=1, kind="melee")
    hero = figure("roman", "A1", "hero")
    foe = figure("nib", "B1", "foe", attacks=[heal_atk, breath, claws], used={"breath": 1})
    g = game([hero, foe])
    assert tactics._attack_on(g, z, foe, foe.cell, hero) == "claws"
    assert tactics._strike(g, z, foe, foe.cell) == ("attack", "roman", "claws")


# --- 9l. quests._gone excludes explicitly named figure IDs from kind counts -------------------------------------


def test_quests_gone_excludes_explicitly_named_figure_from_kind_count():
    z = zone(["....."])
    hero = figure("roman", "A1", "hero")
    nib = figure("nib", "B1", "foe", kind="kobold", status="caught")
    gorp = figure("gorp", "C1", "foe", kind="kobold", status="here")
    g = game([hero, nib, gorp])
    c = content(z)
    quest = {"id": "q1", "done": {"gone": ["nib", "kobold"]}}
    # nib is caught, gorp is still here: nib must NOT be double-counted for "kobold"!
    assert not quests.holds(g, c, quest)
    gorp.status = "caught"
    assert quests.holds(g, c, quest)


# --- 9m. Mage Armor body clothing (non-armour in wears["body"]) -------------------------------------------------


def test_mage_armor_allows_non_armour_clothing_in_body_slot():
    g, c = _fighting({"roman": "I19", "nina": "B2"}, "roman")
    sheet = features.own(g, c, "roman")
    sheet["spells"]["book"] = [*sheet["spells"]["book"], "mage-armor"]
    sheet["spells"]["prepared"] = [*sheet["spells"]["prepared"], "mage-armor"]
    refresh(g, c, g.figures["roman"])
    # Put a non-armour item (no stats.kind == "armor") in body slot
    c = replace(c, items={**c.items, "robe": {"name": "robe"}})
    roman = g.figures["roman"]
    roman.wears["body"] = Held("robe")
    cast = attack.resolve(g, c, "roman", "roman", "mage-armor")
    assert isinstance(cast, dict)
    # Non-hero figure with non-armour robe also gets +3 AC from _numbers(fig, content)
    ally = figure("bob", "I20", "friend", ac=10, wears={"body": Held("robe")})
    g.figures["bob"] = ally
    spell_effects.add(g, c, ally, {"spell": "mage-armor", "name": "Mage Armor", "by": "roman", "kind": "mage-armor"})
    assert ally.ac == 13
