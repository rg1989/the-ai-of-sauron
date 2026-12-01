"""A quest whose rule is a door unlocked is done at the moment the door opens (final play of The Invitation: "The
Varga key" waited for the next DM reply, so "The crypt opens" waited until someone spoke). A walk that makes a
quest's rule hold starts the after-move job, whose settle finishes it (game/table/commands.py move_due)."""

from game.rules import quests
from game.rules.grid import parse_cell
from game.state.model import Held
from game.table.commands import move_due
from game.table.identity import Player
from tests.table.real_world import real_game
from tests.table.tables import HOST, close, make_table
from tests.table.test_unlock import DOOR, INSIDE, OUTSIDE, QUEST, door_content, stage

DONE_AT_DOOR = {**QUEST, "done": {"unlocked": DOOR}}


def test_a_quest_is_due_once_its_rule_holds():
    content = door_content(quest=DONE_AT_DOOR)
    s = stage(content)
    s.game.quests["watch"] = "open"
    s.game.figures["roman"].pack.append(Held("pie"))
    assert not quests.due(s.game, content) and not move_due(s.game, content)
    s.walk("roman", INSIDE)
    assert quests.due(s.game, content) and move_due(s.game, content)
    assert s.game.quests["watch"] == "open"  # due is a question: finish does it


def test_the_walk_through_the_door_finishes_the_quest_with_no_word_said(tmp_path):
    table = make_table(tmp_path)
    try:
        table.content = door_content(quest=DONE_AT_DOOR)
        table.game = real_game({"roman": OUTSIDE, "nina": "AF14"})
        table.subscribe(HOST)
        table.subscribe(Player("p2", ""))
        table.game.quests["watch"] = "open"
        table.game.figures["roman"].pack.append(Held("pie"))
        table.command(HOST, "walk", {"seat": 1, "cell": list(parse_cell(INSIDE))})
        assert table.idle(10)
        assert table.game.quests["watch"] == "done"
    finally:
        close(table)
