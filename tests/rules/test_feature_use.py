"""The class features a hero uses from the turn bar (docs/heroes.md section 5), by the SRD 5.2.1: Second Wind, Action
Surge, Lay on Hands, Bardic Inspiration and Steady Aim, with the bonus action they cost. Real content, Well Lane."""

from game.rules import features
from game.rules.armed import attacks_of
from game.rules.attack import resolve
from game.state.model import Fight
from game.state.view import snapshot
from tests.rules.boards import Dice
from tests.table.real_world import real_content, real_game

FLOOR = {"open": True, "why": "", "busy": None}


def fighting(heroes: dict, first: str, move: int = 6):
    game = real_game(heroes)
    order = [first] + [h for h in heroes if h != first] + ["nib", "gorp"]
    game.fight = Fight(order=order, move_left=move)
    return game, real_content()


def entry(game, hero: str, attack_id: str) -> dict:
    snap = snapshot(game, real_content(), FLOOR, ())
    fig = next(f for f in snap["figures"] if f["id"] == hero)
    return next(a for a in fig["attacks"] if a["id"] == attack_id)


def test_second_wind_is_a_bonus_action_entry_with_its_uses():
    game, _ = fighting({"dottie-ironmuffin": "L23", "nina": "J23"}, "dottie-ironmuffin")
    wind = entry(game, "dottie-ironmuffin", "second-wind")
    assert wind["cost"] == "bonus" and wind["group"] == "feature" and wind["aim"] == "self"
    assert wind["left"] == 2 and wind["level"] == 0


def test_second_wind_heals_1d10_plus_the_fighter_level_and_spends_the_bonus_action():
    game, content = fighting({"dottie-ironmuffin": "L23", "nina": "J23"}, "dottie-ironmuffin")
    dottie = game.figures["dottie-ironmuffin"]
    dottie.hp = 3
    result = resolve(game, content, "dottie-ironmuffin", "dottie-ironmuffin", "second-wind", Dice(5))
    assert result["healed"] == 6 and dottie.hp == 9
    assert game.fight.bonus_used and not game.fight.action_used
    assert features.left(content, game.sheets["dottie-ironmuffin"], "second-wind") == 1
    again = resolve(game, content, "dottie-ironmuffin", "dottie-ironmuffin", "second-wind", Dice(5))
    assert again == "Dottie Ironmuffin has already used the bonus action this turn."
    assert content.heroes["dottie-ironmuffin"].get("spent") is None  # the content's sheet is never changed


def test_second_wind_is_for_the_fighter_alone_and_only_when_hurt():
    game, content = fighting({"dottie-ironmuffin": "L23", "nina": "J23"}, "dottie-ironmuffin")
    assert (
        resolve(game, content, "dottie-ironmuffin", "nina", "second-wind")
        == "Second Wind is for Dottie Ironmuffin alone."
    )
    assert (
        resolve(game, content, "dottie-ironmuffin", "dottie-ironmuffin", "second-wind")
        == "Dottie Ironmuffin is not hurt."
    )


def test_action_surge_gives_the_action_back_once_it_is_used():
    game, content = fighting({"dottie-ironmuffin": "L23", "nina": "J23"}, "dottie-ironmuffin")
    game.sheets["dottie-ironmuffin"] = {**content.heroes["dottie-ironmuffin"], "level": 2}
    game.sheets["dottie-ironmuffin"]["features"] = [*content.heroes["dottie-ironmuffin"]["features"], "action-surge"]
    from game.rules.sheets import refresh

    refresh(game, content, game.figures["dottie-ironmuffin"])
    surge = entry(game, "dottie-ironmuffin", "action-surge")
    assert surge["cost"] == "free" and surge["left"] == 1
    assert "use it first" in resolve(game, content, "dottie-ironmuffin", "dottie-ironmuffin", "action-surge")
    game.fight.action_used = True
    result = resolve(game, content, "dottie-ironmuffin", "dottie-ironmuffin", "action-surge")
    assert result["events"] == [("feature", "dottie-ironmuffin")] and not game.fight.action_used
    assert "no Action Surge left" in resolve(game, content, "dottie-ironmuffin", "dottie-ironmuffin", "action-surge")


def test_lay_on_hands_gives_what_is_missing_from_the_pool_by_touch():
    game, content = fighting({"vex-brimbuckle": "L23", "nina": "K24"}, "vex-brimbuckle")
    nina = game.figures["nina"]
    nina.hp = 2
    result = resolve(game, content, "vex-brimbuckle", "nina", "lay-on-hands")
    assert result["healed"] == 5 and nina.hp == 7 and game.fight.bonus_used
    assert features.left(content, game.sheets["vex-brimbuckle"], "lay-on-hands") == 0
    game.figures["nina"].cell = (2, 2)
    game.fight.bonus_used = False
    game.sheets["vex-brimbuckle"]["spent"]["features"]["lay-on-hands"] = 0
    assert "touch" in resolve(game, content, "vex-brimbuckle", "nina", "lay-on-hands")


def test_bardic_inspiration_gives_a_d6_to_another_hero_who_adds_it_to_a_miss_it_can_mend():
    game, content = fighting({"nina": "J23", "roman": "L23"}, "nina")
    result = resolve(game, content, "nina", "roman", "bardic-inspiration")
    assert game.figures["roman"].inspired == 6 and result["fact"].startswith("Nina gave Roman")
    game.fight.bonus_used = False
    assert "already holds" in resolve(game, content, "nina", "roman", "bardic-inspiration")
    assert "another creature" in resolve(game, content, "nina", "nina", "bardic-inspiration")
    game.fight = Fight(order=["roman", "nina", "nib", "gorp"], move_left=7)
    blow = resolve(game, content, "roman", "nib", "quarterstaff", Dice(4, 5, 3))  # 4+1 misses AC 7; +5 hits
    assert blow["hit"] and "Bardic Inspiration: +5" in blow["notes"] and game.figures["roman"].inspired == 0


def test_a_die_that_cannot_mend_the_miss_is_kept():
    game, content = fighting({"roman": "L23", "nina": "J23"}, "roman", move=7)
    game.figures["roman"].inspired = 6
    blow = resolve(game, content, "roman", "nib", "quarterstaff", Dice(1))
    assert not blow["hit"] and game.figures["roman"].inspired == 6


def test_steady_aim_needs_standing_still_and_gives_advantage_on_the_next_attack():
    game, content = fighting({"tansy-tumbletoe": "L23", "nina": "J23"}, "tansy-tumbletoe")
    sheet = features.own(game, content, "tansy-tumbletoe")
    sheet["features"].append("steady-aim")
    from game.rules.sheets import refresh

    refresh(game, content, game.figures["tansy-tumbletoe"])
    assert any(a.id == "steady-aim" for a in attacks_of(game.figures["tansy-tumbletoe"], content))
    game.fight.move_left = 3
    assert "has moved" in resolve(game, content, "tansy-tumbletoe", "tansy-tumbletoe", "steady-aim")
    game.fight.move_left = 6
    resolve(game, content, "tansy-tumbletoe", "tansy-tumbletoe", "steady-aim")
    assert game.fight.aimed and game.fight.move_left == 0
    blow = resolve(game, content, "tansy-tumbletoe", "nib", "shortsword", Dice(3, 15, 4, 2))
    assert blow["adv"] and "Steady Aim: advantage" in blow["notes"] and not game.fight.aimed


def test_after_steady_aim_the_speed_is_0_for_the_turn_no_dash_and_no_walk():
    """SRD 5.2.1 Steady Aim: "your Speed is 0 until the end of the current turn" (a Dash adds the Speed: 0)."""
    from game.rules import fight
    from game.rules.sheets import refresh

    game, content = fighting({"tansy-tumbletoe": "L23", "nina": "J23"}, "tansy-tumbletoe")
    features.own(game, content, "tansy-tumbletoe")["features"].append("steady-aim")
    refresh(game, content, game.figures["tansy-tumbletoe"])
    resolve(game, content, "tansy-tumbletoe", "tansy-tumbletoe", "steady-aim")
    assert fight.dash_budget(game, "tansy-tumbletoe") == 0
    assert fight.step(game, content, "tansy-tumbletoe", (11, 20), dash=True) == "Your movement is spent."
    resolve(game, content, "tansy-tumbletoe", "nib", "shortsword", Dice(15, 15, 4, 2))
    assert fight.dash_budget(game, "tansy-tumbletoe") == 0
