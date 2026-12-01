"""Light at night (owner, 2026-11-22: "at night I would expect to see lights, torches, candles, fireplaces that light
up some area if within my view"). As on a virtual tabletop (Foundry, Roll20), a lit square is seen from afar when a
hero has a clear line to it; the party's own sight stays the zone's `light` radius. game/rules/sight.py,
game/content/setpieces.py lights_of."""

from dataclasses import replace

from game.content.setpieces import lamps_lit, lights_of
from game.rules import sight
from tests.rules.boards import cell, content, figure, game, zone

OPEN = ["." * 20] * 9


def at_night(rows, lights, *figures, light=7):
    z = replace(zone(rows), light=light, lights=lights)
    return game(list(figures)), content(z)


def test_a_lamp_a_little_past_the_dark_lights_its_squares_for_a_hero_who_has_a_clear_line():
    g, c = at_night(OPEN, (((11, 4), 2),), figure("roman", "B5"), light=6)
    seen = sight.seen(g, c)
    assert cell("J5") in seen and cell("K5") in seen  # lit, and up to 9 off: the light of 6 and three more
    assert cell("L5") not in seen  # the lamp's own square, lit, but 10 squares off


def test_a_lamp_too_far_off_shows_nothing():
    """Owner, 2026-11-22: "if a light source is far from me, I should not see everything around it"."""
    g, c = at_night(OPEN, (((15, 4), 2),), figure("roman", "B5"), light=3)
    assert cell("P5") not in sight.seen(g, c)  # 14 squares off, beyond the light of 3 and three more


def test_a_wall_between_hides_the_lamp():
    rows = [r[:9] + "#" + r[10:] for r in OPEN]
    g, c = at_night(rows, (((15, 4), 2),), figure("roman", "B5"))
    assert cell("P5") not in sight.seen(g, c)


def test_a_lamp_lights_no_square_behind_a_wall_from_it():
    rows = list(OPEN)
    rows[4] = rows[4][:16] + "#" + rows[4][17:]
    g, c = at_night(rows, (((15, 4), 3),), figure("roman", "B5"))
    assert cell("S5") not in sight.seen(g, c)


def test_lamps_are_lit_at_dusk_and_night_and_lit_sets_are_lights():
    assert lamps_lit({"lighting": {"preset": "dusk"}}) and lamps_lit({"lighting": "night"})
    assert not lamps_lit({"lighting": {"preset": "day"}}) and not lamps_lit({})
    assert lamps_lit({"lighting": {"preset": "day", "lamps": 1}})
    sets = {"iron-lamp": {"glows": [{"at": [0, 2, 0]}]}, "barrel": {}, "candle": {"glows": [{}], "light_reach": 1}}
    models = [
        {"set": "iron-lamp", "at": [19.5, 14.5]},
        {"set": "barrel", "at": [3, 3]},
        {"set": "candle", "at": [1, 2]},
    ]
    assert lights_of(models, sets) == (((19, 14), 3), ((1, 2), 1))


def test_karnholt_at_dusk_has_its_lamps():
    from game.content.load import load
    from tests.table.real_world import ROOT

    karnholt = load(ROOT, act="the-invitation").zones["karnholt"]
    assert ((20, 29), 3) in karnholt.lights
