"""Wave 1A combat bug-fix behaviour tests: ammo, turn_left, marks/hide, melee LOS, and opportunity-attack doors."""

from dataclasses import replace

from game.content.model import Door
from game.rules import armed, attack, features, fight, marks, moves, spell_left, tactics, turn_left
from game.rules.sheets import refresh
from game.state.model import Attack, Fight, Held
from tests.rules.boards import Dice, cell, content, door, figure, game, zone
from tests.table.real_world import real_content, real_game


def _fighting(heroes: dict, first: str, move: int = 6):
    g = real_game(heroes)
    g.fight = Fight(order=[first] + [h for h in heroes if h != first] + ["nib", "gorp"], move_left=move)
    return g, real_content()


# --- 1. Infinite ammunition --------------------------------------------------------------------------------------


def test_krug_with_one_arrow_cannot_shoot_a_second_time():
    g, c = _fighting({"krug-fernhollow": "I19", "nina": "B2"}, "krug-fernhollow")
    krug = g.figures["krug-fernhollow"]
    krug.pack = [h for h in krug.pack if h.item != "arrow"] + [Held("arrow")]
    refresh(g, c, krug)
    g.figures["nib"].hp = g.figures["nib"].max_hp = 30
    first = attack.resolve(g, c, "krug-fernhollow", "nib", "longbow", Dice(15, 5, 4))
    assert isinstance(first, dict) and first["hit"]
    assert not any(a.id == "longbow" for a in krug.attacks)
    assert not any(a.id == "longbow" for a in armed.attacks_of(krug, c))
    g.fight.action_used = False
    second = attack.resolve(g, c, "krug-fernhollow", "nib", "longbow", Dice(15, 5, 4))
    assert isinstance(second, str) and "arrows" in second.lower()


def test_armed_and_resolve_refuse_bow_with_stale_attacks_and_no_ammo():
    g, c = _fighting({"krug-fernhollow": "I19", "nina": "B2"}, "krug-fernhollow")
    krug = g.figures["krug-fernhollow"]
    # Remove all arrows without refreshing fig.attacks
    krug.pack = [h for h in krug.pack if h.item != "arrow"]
    assert any(a.id == "longbow" for a in krug.attacks)
    assert not any(a.id == "longbow" for a in armed.attacks_of(krug, c))
    refused = attack.resolve(g, c, "krug-fernhollow", "nib", "longbow", Dice(15, 5))
    assert isinstance(refused, str) and "arrows" in refused.lower()


# --- 2. turn_left.spent() premature auto-end --------------------------------------------------------------------


def test_turn_left_stays_open_for_usable_action_surge():
    g, c = _fighting({"dottie-ironmuffin": "L23", "nina": "J23"}, "dottie-ironmuffin", move=0)
    sheet = features.own(g, c, "dottie-ironmuffin")
    sheet["level"] = 2
    sheet["features"] = [*sheet["features"], "action-surge"]
    dottie = g.figures["dottie-ironmuffin"]
    refresh(g, c, dottie)
    dottie.hp = dottie.max_hp
    g.fight.action_used = True
    assert not turn_left.spent(g, c)
    features.spend(sheet, "action-surge")
    assert turn_left.spent(g, c)


def test_turn_left_stays_open_for_cunning_action_bonus_moves():
    g, c = _fighting({"tansy-tumbletoe": "L23", "nina": "J23"}, "tansy-tumbletoe", move=0)
    sheet = features.own(g, c, "tansy-tumbletoe")
    sheet["level"] = 2
    sheet["features"] = [*sheet["features"], "cunning-action"]
    refresh(g, c, g.figures["tansy-tumbletoe"])
    g.fight.action_used = True
    assert not turn_left.spent(g, c)
    g.fight.bonus_used = True
    assert turn_left.spent(g, c)


def test_spell_left_allows_slot_depleted_ranger_to_move_hunters_mark():
    g, c = _fighting({"krug-fernhollow": "I19", "nina": "B2"}, "krug-fernhollow", move=0)
    krug = g.figures["krug-fernhollow"]
    sheet = features.own(g, c, "krug-fernhollow")
    # Spend all spell slots and free casts of hunters-mark
    sheet["spent"] = {"slots": {"1": 2}, "free": {"hunters-mark": 2}}
    # Concentrating on hunters-mark after previous marked target went down
    krug.concentrating = "hunters-mark"
    g.figures["nib"].effects.append(
        {"spell": "hunters-mark", "name": "Hunter's Mark", "by": "krug-fernhollow", "kind": "mark"}
    )
    g.figures["nib"].status = "caught"
    g.fight.action_used = True
    g.fight.slotted = True
    hm = next(a for a in krug.attacks if a.spell == "hunters-mark")
    assert spell_left.ready(g, c, krug, hm)
    assert not turn_left.spent(g, c)


# --- 3. Permanent Hidden / Dodging ------------------------------------------------------------------------------


def test_duplicate_dodge_disengage_hide_are_guarded_and_marks_clears_all():
    g, c = _fighting({"roman": "B2", "nina": "B3"}, "roman")
    g.fight.hidden = ["roman", "roman"]
    g.fight.dodging = ["roman", "roman"]
    g.fight.reacted = ["nib", "nib"]
    marks.reveal(g, "roman")
    assert "roman" not in g.fight.hidden
    marks.lapse(g, "roman")
    assert "roman" not in g.fight.dodging
    marks.lapse(g, "nib")
    assert "nib" not in g.fight.reacted

    # Repeated dodge/disengage/hide never append duplicates
    g.fight.action_used = False
    moves.use(g, c, "roman", "dodge", "roman")
    g.fight.action_used = False
    moves.use(g, c, "roman", "dodge", "roman")
    assert g.fight.dodging.count("roman") == 1

    g.fight.action_used = False
    moves.use(g, c, "roman", "disengage", "roman")
    g.fight.action_used = False
    moves.use(g, c, "roman", "disengage", "roman")
    assert g.fight.disengaged.count("roman") == 1

    g.fight.action_used = False
    moves.use(g, c, "roman", "hide", "roman", Dice(20))
    g.fight.action_used = False
    moves.use(g, c, "roman", "hide", "roman", Dice(20))
    assert g.fight.hidden.count("roman") == 1


def test_shove_reveals_a_hidden_hero():
    g, c = _fighting({"dottie-ironmuffin": "K23", "nina": "B2"}, "dottie-ironmuffin")
    g.figures["nib"].cell = cell("L23")
    g.fight.hidden.append("dottie-ironmuffin")
    res = moves.use(g, c, "dottie-ironmuffin", "shove", "nib", Dice(20))
    assert isinstance(res, dict)
    assert "dottie-ironmuffin" not in g.fight.hidden


# --- 4. Melee LOS check -----------------------------------------------------------------------------------------


def test_melee_reach_cannot_strike_through_solid_wall_or_shut_door():
    # Wall column at x=1 (B), shut door at B2 (1, 1)
    z = zone(
        [
            ".#.",
            ".+.",
            ".#.",
        ],
        doors=(door("oak door", "B2"),),
    )
    glaive = Attack(id="glaive", name="glaive", to_hit=5, damage="1d10+3", reach=2, kind="melee", use="blade")
    hero = figure("roman", "A1", "hero", attacks=[glaive])
    foe_wall = figure("nib", "C1", "foe")
    foe_door = figure("gorp", "C2", "foe")
    g = game([hero, foe_wall, foe_door])
    c = content(z)
    # Through solid wall (A1 -> C1, gap=2, blocked by B1)
    refused_wall = attack.resolve(g, c, "roman", "nib", "glaive", Dice(15, 5))
    assert isinstance(refused_wall, str)
    # Through shut door (A2 -> C2, gap=2, blocked by shut door B2)
    hero.cell = cell("A2")
    refused_door = attack.resolve(g, c, "roman", "gorp", "glaive", Dice(15, 5))
    assert isinstance(refused_door, str)
    # Open the door -> now melee reach-2 strikes through the open doorway!
    g.doors_open.append(cell("B2"))
    hit = attack.resolve(g, c, "roman", "gorp", "glaive", Dice(15, 5))
    assert isinstance(hit, dict) and hit["hit"]


def test_melee_closing_and_tactics_cannot_hit_across_diagonal_wall_corner():
    # Diagonal corner wall: A1 (0,0) and B2 (1,1) separated by walls at B1 (1,0) and A2 (0,1)
    z = zone(
        [
            ".#.",
            "#..",
            "...",
        ]
    )
    hero = figure("roman", "A1", "hero")
    foe = figure("nib", "B2", "foe")
    g = game([hero, foe])
    g.fight = Fight(order=["roman", "nib"], move_left=6)
    c = content(z)
    # No path around corner -> hero cannot strike across corner
    refused = attack.resolve(g, c, "roman", "nib", "staff", Dice(15, 5))
    assert isinstance(refused, str)
    # Tactics also cannot hit hero across diagonal corner
    assert not tactics._can_hit(g, z, foe.attacks[0], foe.cell, hero)


# --- 6. Opportunity attack drop must not open or unlock downstream doors ----------------------------------------


def test_opportunity_attack_drop_does_not_open_or_unlock_downstream_doors():
    z = zone(
        [
            "......",
            "......",
            "......",
        ],
        doors=(Door(cells=(cell("E2"),), name="iron door", lock=0, key="iron-key"),),
    )
    # Override door to be a story-locked door opened by iron-key
    locked_door = replace(z.doors[0], opens=True)
    z = replace(z, doors=(locked_door,))
    hero = figure("roman", "A2", "hero", hp=2, max_hp=10, ac=10, pack=[Held("iron-key")])
    foe = figure("nib", "B1", "foe", attacks=[Attack(id="claws", name="claws", to_hit=10, damage="1d4+4", reach=1)])
    g = game([hero, foe])
    g.fight = Fight(order=["roman", "nib"], move_left=6)
    c = content(z, items={"iron-key": {"name": "iron key"}})
    # Roman walks A2 -> B2 -> C2 -> D2 -> E2 -> F2; leaving C2 provokes nib (at B1, reach 1 covers A2, B2, C2)
    # Nib hits for >= 2 damage and drops Roman at C2, BEFORE Roman ever reaches the door at E2!
    found = fight.step(g, c, "roman", "F2", rng=Dice(15, 4))
    assert not isinstance(found, str)
    assert hero.down and hero.cell == cell("C2")
    assert cell("E2") not in g.doors_open
    assert g.doors_unlocked == []
