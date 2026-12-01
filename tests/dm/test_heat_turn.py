"""The explicit level is what it says (docs/notes/loose-ends.md, piece 3). At `explicit` GLM played its scenes as
tamely as at `veiled`: the level only said a scene "may" be played openly, far up a long prompt, while the VOICE
rule (2 to 4 lines) and the act's "about three sentences a description" said the opposite, and the turn prompt never
named the level. Now the system block puts the fixed rules first and tells the level as an order, and every turn
where an interlude is open or could open (game/dm/reply_room.py) carries an INTERLUDE part near its end: the fixed
rules again, then at `explicit` the whole scene at length, at `veiled` one line and a cut."""

from game.dm.fake import FakeBrain
from game.dm.prompt import system_prompt, turn_prompt
from game.dm.prompt_mature import FIXED, LEVELS, turn_part
from game.dm.turn import answer
from game.state import romance
from tests.table.mature_act import mature_stage
from tests.table.real_world import real_content, real_game

SAID = ("roman", "I take Maple's hand and we go up to her room.")
NOTHING = {"steps": [{"say": {"by": "narrator", "text": "The fire crackles.", "mood": ""}}], "uses_action": False}


def courting(level: str, bond: str = "lover"):
    stage = mature_stage()
    stage.game.heat = level
    romance.set_bond(stage.game, "roman", "maple", bond)
    return stage


def test_the_fixed_rules_come_before_the_level_at_both_levels():
    for level in ("veiled", "explicit"):
        stage = courting(level)
        text = system_prompt(stage.content, stage.game)
        assert text.index(FIXED[0]) < text.index(FIXED[-1]) < text.index(LEVELS[level])


def test_the_explicit_level_is_an_order_to_play_the_scene_at_length():
    said = LEVELS["explicit"].lower()
    assert "may" not in said.split()
    assert "at length" in said and "explicit" in said
    assert "cut away" in said and "afterwards" in said  # told not to


def test_the_explicit_level_lifts_the_short_line_rules_for_an_interlude_only():
    stage = courting("explicit")
    text = system_prompt(stage.content, stage.game)
    assert "VOICE" in LEVELS["explicit"] and "house rule" in LEVELS["explicit"]
    assert LEVELS["explicit"] in text and LEVELS["veiled"] not in text


def test_a_turn_where_an_interlude_can_open_names_the_level_and_the_people():
    stage = courting("explicit")
    part = turn_part(stage.game, stage.content, "roman")
    assert part.startswith("INTERLUDE (Scenes: Explicit)")
    assert "Maple Crumbsworth (maple, lover)" in part
    assert part in turn_prompt(stage.game, stage.content, SAID)


def test_the_turn_part_tells_the_fixed_rules_before_the_scene():
    for level in ("veiled", "explicit"):
        part = turn_part(courting(level).game, courting(level).content, "roman")
        assert part.index("every character is an adult") < part.index("If this reply opens")
        assert '"no"' in part and "nothing is forced" in part


def test_the_veiled_turn_part_cuts_away_after_one_line():
    part = turn_part(courting("veiled").game, courting("veiled").content, "roman")
    assert part.startswith("INTERLUDE (Scenes: Veiled)")
    assert "one line, then cut away to afterwards" in part
    assert "at length" not in part


def test_the_explicit_turn_part_asks_for_the_whole_scene():
    part = turn_part(courting("explicit").game, courting("explicit").content, "roman")
    assert "6 to 10 lines" in part and "plain explicit words" in part
    assert "about three sentences" in part  # the act's house rule is named as not binding


def test_no_part_where_no_interlude_can_open():
    assert turn_part(courting("explicit", "warm").game, courting("explicit", "warm").content, "roman") == ""
    assert turn_part(courting("explicit").game, courting("explicit").content, "nina") == ""
    game = real_game()
    game.heat = "explicit"
    assert turn_part(game, real_content(), "roman") == ""
    assert "INTERLUDE" not in turn_prompt(game, real_content(), SAID)


def test_an_open_interlude_keeps_its_part_in_an_engine_ask():
    stage = courting("explicit")
    stage.game.interlude = {"hero": "roman", "with": ["maple"], "card": "interlude-inn-room"}
    part = turn_part(stage.game, stage.content, None)
    assert part.startswith("INTERLUDE (Scenes: Explicit)") and "Maple Crumbsworth (maple, lover)" in part


def test_the_brain_hears_the_part_in_the_turn():
    stage = courting("explicit")
    brain = FakeBrain(NOTHING)
    answer(stage, stage.content, brain, "roman", SAID[1])
    assert "INTERLUDE (Scenes: Explicit)" in brain.calls[0][1]
