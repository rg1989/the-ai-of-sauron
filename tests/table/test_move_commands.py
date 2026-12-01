"""The basic moves and the foes' free swings through the table's commands (docs/action-panel.md section 2): a move
goes through POST /api/attack like any entry and the DM tells it; a refused move is a 409 in words; a walk out of a
foe's reach is told to the DM as the free swing it drew."""

import pytest

from game.rules import fight
from game.rules.grid import parse_cell
from game.state.model import Fight
from game.table.errors import Refused
from game.table.identity import Player
from tests.table.real_world import real_game
from tests.table.tables import HOST, Echo, close, make_table

P2 = Player("p2", "")


@pytest.fixture
def table(tmp_path):
    made = make_table(tmp_path, brain=Echo())
    made.game = real_game({"roman": "L23", "nina": "B2"})
    made.game.fight = Fight(order=["roman", "nina", "nib", "gorp"])
    fight.begin_turn(made.game)
    made.game.difficulty = "standard"
    for player in (HOST, P2):
        made.subscribe(player)
    yield made
    close(made)


def asks(table) -> list[str]:
    return [user for _, user in table.brain.calls]


def test_dodge_through_the_attack_command_is_told_to_the_dm(table):
    table.command(HOST, "attack", {"seat": 1, "target": "roman", "attack": "dodge"})
    assert table.idle(10)
    assert table.game.fight.dodging == ["roman"] and table.game.fight.action_used
    assert any("Roman dodges" in user for user in asks(table))


def test_a_refused_move_is_409_in_words(table):
    with pytest.raises(Refused) as refused:
        table.command(HOST, "attack", {"seat": 1, "target": "roman", "attack": "hide"})
    assert refused.value.status == 409 and refused.value.reason == "A foe can see Roman: nowhere to hide."


def test_a_walk_out_of_reach_tells_the_free_swing(table):
    table.game.figures["roman"].hp = 30
    table.command(HOST, "walk", {"seat": 1, "cell": list(parse_cell("L19"))})
    assert table.idle(10)
    assert sorted(table.game.fight.reacted) == ["gorp", "nib"]
    assert any("took a free swing" in user for user in asks(table))
