"""The check of the tints a zone builds with and of its own light (game/content/check_tints.py,
game/content/check_lighting.py; docs/notes/last-look.md pieces 1 and 2): a tint is a colour "#rrggbb"; a zone's
lighting is a preset's name or {"preset", a preset's fields}, each field the shape the board reads."""

from dataclasses import replace

from game.content import check_lighting, check_tints
from game.content.load import load
from tests.table.real_world import ROOT, real_content


def with_diorama(content, zone_id, **diorama):
    zone = content.zones[zone_id]
    zones = {**content.zones, zone_id: replace(zone, diorama={**zone.diorama, **diorama})}
    return replace(content, zones=zones)


def test_the_real_zones_pass():
    for content in (real_content(), load(ROOT, act="the-invitation")):
        assert check_tints.problems(content) == []
        assert check_lighting.problems(content) == []


def test_a_recipe_s_tints_are_colours():
    recipe = {
        "walls": {"piece": "wall-stone", "tint": "#a0a49c"},
        "roof": {"piece": "roof-slate", "tint": "grey", "gableTint": "#5a5a5a"},
        "doorTint": "#6050",
        "windowTint": "#707478",
    }
    assert check_tints.recipe_problems("karnholt-stone", recipe) == [
        "recipe karnholt-stone: roof.tint 'grey' is not a colour written #rrggbb",
        "recipe karnholt-stone: doorTint '#6050' is not a colour written #rrggbb",
    ]
    assert check_tints.recipe_problems("plain", {"walls": {"piece": "wall"}}) == []


def test_a_zone_s_tile_and_set_tints_are_colours():
    tiles3d = {
        "barrel": [{"model": "props/Barrel.gltf", "tint": "#5c5048"}, {"model": "props/Barrel.gltf", "tint": "dark"}],
        "table": {"run": {"model": "props/Table.gltf", "tint": "#4a4038", "top": [{"model": "m", "tint": 7}]}},
    }
    models = [
        {"set": "woodpile", "at": [1, 1], "tint": "#6a6a6a"},
        {"set": "woodpile", "at": [2, 2], "tint": "#zzzzzz"},
    ]
    bad = with_diorama(real_content(), "thimblewick", tiles3d=tiles3d, models=models)
    assert check_tints.zone_problems(bad.zones["thimblewick"]) == [
        "zone thimblewick: tiles3d barrel choice 2 tint 'dark' is not a colour written #rrggbb",
        "zone thimblewick: tiles3d table run top 1 tint 7 is not a colour written #rrggbb",
        "zone thimblewick: models 2 (woodpile) tint '#zzzzzz' is not a colour written #rrggbb",
    ]


def test_a_lighting_is_a_preset_s_name():
    for name in ("sky", "day", "dusk", "night", "overcast", "torch"):
        assert check_lighting.problems(with_diorama(real_content(), "thimblewick", lighting=name)) == []
    assert check_lighting.problems(with_diorama(real_content(), "thimblewick", lighting="gloom")) == [
        "zone thimblewick: lighting 'gloom' is not a preset (sky, day, dusk, night, overcast, torch)"
    ]


def test_a_zone_s_own_light_is_checked_field_by_field():
    good = {
        "preset": "dusk",
        "sun": {"colour": "#c9b8a2", "strength": 1.4, "from": [-3, 1, 1]},
        "sky": {"top": "#5c6676", "bottom": "#2a2c30", "strength": 1.2},
        "shadow": 0.45,
        "ground": [0.7, 0.72, 0.78],
        "haze": "#2a2e36",
        "lamps": 1,
        "post": {"vignette": 0.6},
    }
    assert check_lighting.problems(with_diorama(real_content(), "thimblewick", lighting=good)) == []
    bad = {
        "preset": "gloom",
        "sun": {"colour": "orange", "from": [0, 0, 0], "heat": 2},
        "sky": {"top": "#5c6676", "strength": "lots"},
        "ground": [0.7, 0.72],
        "haze": 3,
        "fog": "#000000",
        "post": {"glow": -1},
    }
    assert check_lighting.problems(with_diorama(real_content(), "thimblewick", lighting=bad)) == [
        "zone thimblewick: lighting preset 'gloom' is not a preset (sky, day, dusk, night, overcast, torch)",
        "zone thimblewick: lighting fog is not a field of a light (preset, sun, sky, shadow, ground, seen, cutout, "
        "shade, haze, lamps, indoor, indoorFill, figureFill, post)",
        "zone thimblewick: lighting sun.colour 'orange' is not a colour written #rrggbb",
        "zone thimblewick: lighting sun.from [0, 0, 0] is three numbers [east, up, south], not all 0",
        "zone thimblewick: lighting sun.heat is not a field of it (colour, strength, from)",
        "zone thimblewick: lighting sky.strength 'lots' is a number 0 or more",
        "zone thimblewick: lighting ground [0.7, 0.72] is three numbers 0 or more [red, green, blue]",
        "zone thimblewick: lighting haze 3 is not a colour written #rrggbb",
        "zone thimblewick: lighting post.glow -1 is a number 0 or more",
    ]


def test_the_check_knows_the_board_s_presets():
    presets = (ROOT.parent / "web" / "js" / "board" / "diorama" / "presets.js").read_text()
    for name in check_lighting.PRESETS:
        assert f"\n  {name}: {{" in presets, name


def test_a_set_part_s_tint_and_lamp_light():
    good = {"parts": [{"model": "m", "tint": "#1a1918", "lampLight": 0.15}, {"model": "m"}]}
    assert check_tints.set_problems("iron-lamp", good) == []
    bad = {"parts": [{"model": "m", "tint": "black", "lampLight": 2}]}
    assert check_tints.set_problems("iron-lamp", bad) == [
        "set iron-lamp: part 1 tint 'black' is not a colour written #rrggbb",
        "set iron-lamp: part 1 lampLight 2 is a number from 0 to 1",
    ]
