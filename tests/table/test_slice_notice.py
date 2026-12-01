"""The two-screen slice (tools/playthrough/slice.py walks): Roman walks out of the tower to [10, 17], Nina to Well
Lane [11, 19], Roman closer to [10, 20] if nobody noticed; the pie thieves must notice a hero on the way, so the
fight starts. With the cones (docs/sight-and-sneak.md) that holds only because Nib and Gorp face up the lane."""

from game.rules import notice, walk, watch
from game.rules.grid import cell_name
from tests.table.real_world import real_content, real_game

WALKS = (("roman", (8, 14)), ("roman", (10, 17)), ("nina", (11, 19)), ("roman", (10, 20)))


def at_the_spawns():
    """The start of play: the heroes on the start zone's spawns, Folio where the act puts him (beside them)."""
    content = real_content()
    spawns = [cell_name(tuple(c)) for c in content.zones["thimblewick"].spawns[:2]]
    game = real_game({"roman": spawns[0], "nina": spawns[1]}, known=False)
    game.figures["folio"].cell = content.act.people["folio"].cell
    return game


def walk_the_slice(game, sneaking=False):
    content = real_content()
    for hero in ("roman", "nina"):
        game.figures[hero].sneaking = sneaking
    for hero, goal in WALKS:
        found = walk.walk(game, content, hero, goal)
        assert not isinstance(found, str), found
        walk.follow(game, content, hero)
        if notice.noticed(game, content):
            return hero, found[0][-1]
    return None, None


def test_the_pie_thieves_notice_a_hero_on_the_slices_walk():
    game = at_the_spawns()
    hero, stop = walk_the_slice(game)
    assert hero is not None, "nobody noticed the party on the slice's walk"
    assert notice.noticed(game, real_content()) == ["pie-thieves"]
    assert "nib" in [f.id for f in watch.who_sees(game, real_content())]


def test_sneaking_the_same_way_gets_closer_before_the_thieves_notice():
    loud = at_the_spawns()
    assert walk_the_slice(loud) == ("roman", (9, 19))  # he stops where he first sees the thieves (watch.spot_at)
    quiet = at_the_spawns()
    assert walk_the_slice(quiet, sneaking=True) == ("roman", (10, 20))  # 2 squares: the near half of his sight
