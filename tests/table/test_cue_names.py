"""Nothing happens without a picture (owner, 2026-11-15: "healing effects have no graphical visualization").

The one list of cues (web/js/board/figures/cues.json) is what the board plays. The server may send only those cues,
and a plain state beat only for a name of the quiet list (each with its reason). Every event the rules tell has its
cue. These tests read the code itself, so a new cue or event written anywhere in game/ fails here until it is in the
list (and the node test tests/js/figures-cue-names.test.mjs then asks for its handler on the board).
"""

import re
from pathlib import Path

import pytest

from game.rules import defeat
from game.table import cue_names, stage_attack, stage_spell, stage_turn_moves
from tests.table.real_world import real_stage

GAME = Path(__file__).resolve().parents[2] / "game"
CUE_CALL = re.compile(r"""\b_?cue\(\s*["'](\w+)["']""")
STATE_CALL = re.compile(r"""record\(\s*["']state["'][^)]*?what=["'](\w+)["']""", re.S)
TABLE_CALL = re.compile(r"""publish_state\([^)]*?what=["'](\w+)["']""", re.S)
RULES_EVENT = re.compile(r"""told\(\(\s*["'](\w+)["']""")


def sources(folder: Path):
    for path in sorted(folder.rglob("*.py")):
        yield path, path.read_text(encoding="utf-8")


def found(pattern: re.Pattern, folder: Path) -> dict[str, str]:
    """Every name the pattern finds in the folder's code, with the file it was found in."""
    names = {}
    for path, text in sources(folder):
        for name in pattern.findall(text):
            names[name] = path.name
    return names


def test_the_list_has_cues_and_quiet_names_each_with_its_words():
    cues, quiet = cue_names.load()
    assert {"hit", "heal", "down", "join_party", "turn"} <= set(cues)
    assert all(isinstance(words, str) and len(words) > 10 for words in [*cues.values(), *quiet.values()])
    assert not set(cues) & set(quiet)


def test_every_cue_the_server_can_send_is_in_the_list():
    sent = found(CUE_CALL, GAME)
    assert sent, "the scan found no cue at all: the pattern is out of date"
    missing = {name: where for name, where in sent.items() if name not in cue_names.CUES}
    assert not missing, f"cues with no picture on the board: {missing}"


def test_a_state_beat_is_sent_only_for_a_quiet_name():
    sent = found(STATE_CALL, GAME)
    assert "action_used" in sent, "the scan found no state beat: the pattern is out of date"
    loud = {name: where for name, where in sent.items() if name not in cue_names.QUIET}
    assert not loud, f"state beats for things a player would see: {loud}"


def test_a_tables_own_state_beat_is_sent_only_for_a_name_of_the_table_list():
    sent = found(TABLE_CALL, GAME)
    assert "difficulty" in sent, "the scan found no table state beat: the pattern is out of date"
    unlisted = {name: where for name, where in sent.items() if name not in cue_names.TABLE}
    assert not unlisted, f"table state beats outside cue_names.TABLE (docs/contracts.md section 3): {unlisted}"
    assert not cue_names.TABLE & (cue_names.CUES | cue_names.QUIET)


def test_every_event_the_rules_tell_becomes_a_cue():
    told = found(RULES_EVENT, GAME / "rules")
    assert {"hit", "miss", "heal", "down", "drop"} <= set(told)
    for status in defeat.GONE:  # told by its name in a variable (game/rules/catch.py): caught, slain, rested
        assert stage_attack.CUE_OF[status] in cue_names.CUES, f"the end {status} has no cue"
    for name in told:
        if name == "step":
            continue  # the attacker's step into reach: the walk cue before the roll
        if name in stage_spell.ROLLED or name in stage_turn_moves.ROLLED:
            continue  # a spell's strike, a Concentration save, Hide's Stealth and Shove's save are roll beats
        assert stage_attack.CUE_OF[name] in cue_names.CUES, f"rules event {name} has no cue"


def test_the_stagehand_refuses_a_cue_the_board_does_not_play():
    stage = real_stage()
    with pytest.raises(ValueError, match="no cue"):
        stage.cue("dance", who="nib")
    with pytest.raises(ValueError, match="shows nothing"):
        stage.record("state", what="heal", who="roman")
    stage.record("state", what="action_used", who="roman")  # a quiet name is fine
