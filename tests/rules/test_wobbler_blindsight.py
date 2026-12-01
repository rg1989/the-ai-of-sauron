"""The Wobbler's blindsight (the gelatinous cube's 12 squares) notices all round, sneaking or not, but never past its
own sight of 4: at 12 it would notice a hero on the toll bridge, far out of the party's sight in the Underburrow's
light of 5 (docs/notes/sight-and-sneak-server.md decision 1). Real content."""

from game.rules import notice
from game.rules.grid import cell_name
from tests.table.real_world import real_content, real_game


def underburrow(roman, sneaking=False):
    game = real_game({"roman": cell_name(roman), "nina": "B2"}, zone="underburrow")
    game.figures["nina"].zone = "thimblewick"
    game.figures["roman"].sneaking = sneaking
    return game


def test_the_wobbler_has_blindsight_and_faces_the_bridge():
    wobbler = real_game().figures["wobbler"]
    assert (wobbler.cell, wobbler.facing, wobbler.blindsight, wobbler.sight) == ((36, 19), 270, 12, 4)


def test_behind_it_a_sneaking_hero_is_still_noticed_within_its_sight():
    assert notice.noticed(underburrow((39, 19), sneaking=True), real_content()) == ["wobbler"]


def test_on_the_bridge_eleven_squares_off_nobody_is_noticed():
    assert notice.noticed(underburrow((25, 19)), real_content()) == []
    assert notice.noticed(underburrow((31, 19)), real_content()) == []  # 5 squares: past its sight
