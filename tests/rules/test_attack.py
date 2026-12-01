from game.rules import fight
from game.rules.attack import resolve
from tests.rules.boards import BOW, Dice, cell, content, figure, game, pies, zone

FIELD = ["............"] * 5


def board(*figures, rows=FIELD, kinds=None):
    return game(list(figures)), content(zone(rows), kinds=kinds)


def test_a_melee_hit_hurts_and_knocks_the_right_hand_item_loose():
    g, c = board(figure("roman", "B2"), figure("nib", "C2", side="foe", holds=pies()))
    out = resolve(g, c, "roman", "nib", "staff", Dice(15, 4))
    assert out["hit"] is True and out["crit"] is False
    assert out["damage"] == 7
    assert out["roll"]["total"] == 20
    assert g.figures["nib"].hp == 3
    assert out["events"] == [("hit", "nib"), ("drop", "g1")]
    assert list(g.figures["nib"].holds) == ["left"]
    assert g.ground[0].cell == cell("C2")


def test_with_only_a_left_hand_item_that_one_drops():
    g, c = board(figure("roman", "B2"), figure("nib", "C2", side="foe", holds=pies(right=False)))
    out = resolve(g, c, "roman", "nib", "staff", Dice(15, 4))
    assert out["events"] == [("hit", "nib"), ("drop", "g1")]
    assert g.figures["nib"].holds == {}


def test_a_miss_changes_nothing():
    g, c = board(figure("roman", "B2"), figure("nib", "C2", side="foe", holds=pies()))
    out = resolve(g, c, "roman", "nib", "staff", Dice(2))
    assert out["hit"] is False and out["damage"] == 0
    assert out["events"] == [("miss", "nib")]
    assert g.figures["nib"].hp == 10 and g.ground == []


def test_at_zero_hp_a_creature_drops_everything_and_is_caught():
    nib = figure("nib", "C2", side="foe", holds=pies(), hp=5, max_hp=5)
    g, c = board(figure("roman", "B2"), nib)
    out = resolve(g, c, "roman", "nib", "staff", Dice(15, 4))
    assert out["events"] == [("hit", "nib"), ("drop", "g1"), ("drop", "g2"), ("caught", "nib")]
    assert nib.hp == 0 and nib.status == "caught" and nib.holds == {}
    assert g.pages == ["kobold"]


def test_a_crit_doubles_the_damage_dice():
    g, c = board(figure("roman", "B2"), figure("nib", "C2", side="foe", hp=30, max_hp=30))
    out = resolve(g, c, "roman", "nib", "staff", Dice(20, 4, 5))
    assert out["crit"] is True
    assert out["damage"] == 12


def test_a_hero_at_zero_hp_is_down_and_drops_nothing():
    roman = figure("roman", "B2", hp=3, holds=pies())
    g, c = board(roman, figure("nib", "C2", side="foe"))
    out = resolve(g, c, "nib", "roman", "claws", Dice(15, 4))
    assert out["events"] == [("hit", "roman"), ("down", "roman")]
    assert roman.hp == 0 and roman.down is True and len(roman.holds) == 2


def test_on_their_turn_a_hero_closes_in_and_spends_the_movement():
    g, c = board(figure("roman", "A2", speed=6), figure("nib", "E2", side="foe"))
    fight.start(g, c, ["nib"], Dice(10, 10), opener="roman")
    out = resolve(g, c, "roman", "nib", "staff", Dice(15, 4))
    kind, steps = out["events"][0]
    assert kind == "step"
    assert steps[0] == cell("A2") and steps[-1] == cell("D2")
    assert g.figures["roman"].cell == cell("D2")
    assert g.fight.move_left == 3
    assert g.fight.action_used is True
    assert out["events"][1] == ("hit", "nib")


def test_a_target_too_far_for_the_movement_left_is_refused():
    g, c = board(figure("roman", "A2", speed=3), figure("nib", "J2", side="foe"))
    fight.start(g, c, ["nib"], Dice(10, 10), opener="roman")
    assert resolve(g, c, "roman", "nib", "staff", Dice(15, 4)) == "Nib is too far to reach this turn."
    assert g.figures["roman"].cell == cell("A2")
    assert g.fight.move_left == 3 and g.fight.action_used is False


def test_outside_a_fight_melee_needs_the_target_beside():
    g, c = board(figure("roman", "A2"), figure("nib", "E2", side="foe"))
    assert resolve(g, c, "roman", "nib", "staff", Dice(15, 4)) == "Nib is out of reach."


def test_only_the_current_figure_attacks_and_only_once():
    g, c = board(figure("roman", "B2"), figure("nina", "B3"), figure("nib", "C2", side="foe", hp=30, max_hp=30))
    fight.start(g, c, ["nib"], Dice(10, 1, 1), opener="roman")
    assert resolve(g, c, "nina", "nib", "staff", Dice(15, 4)) == "It is not Nina's turn."
    resolve(g, c, "roman", "nib", "staff", Dice(15, 4))
    assert resolve(g, c, "roman", "nib", "staff", Dice(15, 4)) == "Roman has already used the action this turn."


def test_unknown_attack_or_absent_target_is_refused():
    g, c = board(figure("roman", "B2"), figure("nib", "C2", side="foe"))
    assert resolve(g, c, "roman", "nib", "fireball", Dice()) == "Roman has no attack called fireball."
    g.figures["nib"].status = "caught"
    assert resolve(g, c, "roman", "nib", None, Dice()) == "Nib is not here."


def test_no_attack_id_means_the_first_attack():
    g, c = board(figure("roman", "B2"), figure("nib", "C2", side="foe"))
    assert resolve(g, c, "roman", "nib", None, Dice(15, 4))["attack"] == "staff"


def test_a_ranged_attack_needs_range_and_a_clear_line():
    archer = figure("tansy", "A1", attacks=[BOW])
    g, c = board(archer, figure("nib", "L1", side="foe"))
    assert resolve(g, c, "tansy", "nib", "shortbow", Dice(15, 4))["hit"] is True
    rows = ["....#.......", "....#......."]
    g, c = board(figure("tansy", "A1", attacks=[BOW]), figure("nib", "L1", side="foe"), rows=rows)
    assert resolve(g, c, "tansy", "nib", "shortbow", Dice()) == "Tansy cannot see Nib from there."
    far = ["." * 20]
    g, c = board(figure("tansy", "A1", attacks=[BOW]), figure("nib", "T1", side="foe"), rows=far)
    assert resolve(g, c, "tansy", "nib", "shortbow", Dice()) == "Nib is out of range of the shortbow (19 squares)."


def test_a_ranged_attack_with_a_foe_beside_has_disadvantage():
    archer = figure("tansy", "A1", attacks=[BOW])
    g, c = board(archer, figure("nib", "L1", side="foe"), figure("gorp", "B2", side="foe"))
    out = resolve(g, c, "tansy", "nib", "shortbow", Dice(18, 3))
    assert out["dis"] is True
    assert out["roll"]["natural"] == 3 and out["hit"] is False


def test_pack_tactics_gives_advantage_with_an_ally_beside_the_target():
    g, c = board(figure("roman", "C2"), figure("nib", "B2", side="foe"), figure("gorp", "D2", side="foe"))
    out = resolve(g, c, "gorp", "roman", "claws", Dice(3, 15, 2))
    assert out["adv"] is True
    assert out["roll"]["rolls"] == [3, 15] and out["hit"] is True


def test_no_pack_tactics_alone_or_without_the_trait():
    g, c = board(figure("roman", "C2"), figure("gorp", "D2", side="foe"))
    assert resolve(g, c, "gorp", "roman", "claws", Dice(3))["adv"] is False
    kinds = {"kobold": {"name": "kobold", "traits": []}}
    g, c = board(figure("roman", "C2"), figure("nib", "B2", side="foe"), figure("gorp", "D2", side="foe"), kinds=kinds)
    assert resolve(g, c, "gorp", "roman", "claws", Dice(3))["adv"] is False


def test_a_down_ally_gives_no_pack_tactics():
    nib = figure("nib", "B2", side="foe", status="caught")
    g, c = board(figure("roman", "C2"), nib, figure("gorp", "D2", side="foe"))
    assert resolve(g, c, "gorp", "roman", "claws", Dice(3))["adv"] is False
