"""A turn's action and bonus action (SRD 5.2.1): the extra attack of a second Light weapon, Two-Weapon Fighting, a
rogue's Cunning Action dash, and when a hero's turn has nothing left. Real content, Well Lane."""

from game.rules import fight, turn_left
from game.rules.attack import resolve
from game.rules.sheets import refresh
from game.state.model import Fight, Held
from game.state.view import snapshot
from tests.rules.boards import Dice
from tests.table.real_world import real_content, real_game


def fighting(heroes: dict, first: str, move: int = 6):
    game = real_game(heroes)
    game.fight = Fight(order=[first] + [h for h in heroes if h != first] + ["nib", "gorp"], move_left=move)
    return game, real_content()


def two_blades(game, hero: str = "tansy-tumbletoe"):
    fig = game.figures[hero]
    dagger = next(h for h in fig.pack if h.item == "dagger")
    fig.pack.remove(dagger)
    fig.holds["left"] = Held("dagger")
    refresh(game, real_content(), fig)
    return fig


def test_a_light_weapon_in_each_hand_offers_the_other_as_a_bonus_attack_without_the_modifier():
    game, _ = fighting({"tansy-tumbletoe": "L23", "nina": "B2"}, "tansy-tumbletoe")
    fig = two_blades(game)
    off = {a.id: a for a in fig.attacks if a.id.endswith("-offhand")}
    assert set(off) == {"shortsword-offhand", "dagger-offhand"}
    assert off["dagger-offhand"].bonus and off["dagger-offhand"].damage == "1d4" and off["dagger-offhand"].to_hit == 5


def test_two_weapon_fighting_adds_the_modifier_to_the_extra_attack():
    game, content = fighting({"tansy-tumbletoe": "L23", "nina": "B2"}, "tansy-tumbletoe")
    game.sheets["tansy-tumbletoe"] = {**content.heroes["tansy-tumbletoe"], "feats": ["alert", "two-weapon-fighting"]}
    fig = two_blades(game)
    assert next(a for a in fig.attacks if a.id == "dagger-offhand").damage == "1d4+3"


def test_the_extra_attack_comes_only_after_a_light_weapon_attack_and_takes_the_bonus_action():
    game, content = fighting({"tansy-tumbletoe": "L23", "nina": "B2"}, "tansy-tumbletoe")
    two_blades(game)
    game.figures["nib"].hp = 30
    early = resolve(game, content, "tansy-tumbletoe", "nib", "dagger-offhand")
    assert "only after attacking with a light one" in early
    resolve(game, content, "tansy-tumbletoe", "nib", "shortsword", Dice(15, 4))
    assert game.fight.light == "right" and game.fight.action_used
    assert "other hand" in resolve(game, content, "tansy-tumbletoe", "nib", "shortsword-offhand")
    blow = resolve(game, content, "tansy-tumbletoe", "nib", "dagger-offhand", Dice(15, 15, 2, 3))  # Vex: advantage
    assert blow["damage"] == 2 + 3 and "Sneak Attack: +3 (1d6)" in blow["notes"] and game.fight.bonus_used
    again = resolve(game, content, "tansy-tumbletoe", "nib", "dagger-offhand")
    assert again == "Tansy Tumbletoe has already used the bonus action this turn."


def test_a_new_turn_gives_back_the_action_the_bonus_action_and_the_once_a_turn_features():
    game, _ = fighting({"tansy-tumbletoe": "L23", "nina": "B2"}, "tansy-tumbletoe")
    game.fight.order = ["tansy-tumbletoe", "nina"]
    battle = game.fight
    battle.action_used, battle.bonus_used, battle.once, battle.light = True, True, ["sneak-attack"], "right"
    fight.end_turn(game)
    fight.end_turn(game)
    assert (battle.action_used, battle.bonus_used, battle.once, battle.light) == (False, False, [], "")


def test_cunning_action_pays_the_dash_with_the_bonus_action_first():
    game, content = fighting({"tansy-tumbletoe": "L23", "nina": "B2"}, "tansy-tumbletoe")
    game.sheets["tansy-tumbletoe"] = dict(content.heroes["tansy-tumbletoe"])
    game.sheets["tansy-tumbletoe"]["features"] = [*content.heroes["tansy-tumbletoe"]["features"], "cunning-action"]
    game.fight.move_left = 1
    assert fight.dash_budget(game, "tansy-tumbletoe") == 7
    found = fight.step(game, content, "tansy-tumbletoe", (11, 26), dash=True)
    assert not isinstance(found, str)
    assert game.fight.bonus_used and not game.fight.action_used


def test_without_cunning_action_the_dash_takes_the_action():
    game, content = fighting({"tansy-tumbletoe": "L23", "nina": "B2"}, "tansy-tumbletoe")
    game.fight.move_left = 1
    fight.step(game, content, "tansy-tumbletoe", (11, 26), dash=True)
    assert game.fight.action_used and not game.fight.bonus_used


def test_a_turn_is_spent_only_when_no_bonus_action_is_left_to_take():
    game, content = fighting({"nina": "J23", "roman": "L23"}, "nina")
    game.fight.action_used, game.fight.move_left = True, 0
    assert not turn_left.spent(game, content)  # Bardic Inspiration for Roman is still there
    for friend in ("roman", "folio", "professor"):  # the Professor and Folio are on the party's side too
        game.figures[friend].inspired = 6
    assert turn_left.spent(game, content)  # nobody in range lacks a die
    game.figures["roman"].inspired = 0
    game.fight.bonus_used = True
    assert turn_left.spent(game, content)
    game, content = fighting({"roman": "L23", "nina": "J23"}, "roman", move=0)
    game.fight.action_used = True
    assert turn_left.spent(game, content)


def test_second_wind_keeps_the_turn_open_only_while_the_fighter_is_hurt():
    game, content = fighting({"dottie-ironmuffin": "L23", "nina": "J23"}, "dottie-ironmuffin", move=0)
    game.fight.action_used = True
    assert turn_left.spent(game, content)
    game.figures["dottie-ironmuffin"].hp -= 1
    assert not turn_left.spent(game, content)


def test_after_a_light_attack_the_bar_offers_only_the_other_hands_extra_attack():
    game, content = fighting({"tansy-tumbletoe": "L23", "nina": "B2"}, "tansy-tumbletoe")
    two_blades(game)
    game.figures["nib"].hp = 30

    def offered():
        shown = next(f for f in snapshot(game, content, {"open": True}, [])["figures"] if f["id"] == "tansy-tumbletoe")
        return {a["id"] for a in shown["attacks"] if a["id"].endswith("-offhand")}

    assert offered() == {"shortsword-offhand", "dagger-offhand"}
    resolve(game, content, "tansy-tumbletoe", "nib", "shortsword", Dice(15, 4))
    assert offered() == {"dagger-offhand"}
