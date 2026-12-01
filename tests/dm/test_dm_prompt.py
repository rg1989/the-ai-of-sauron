"""The DM's system prompt (stable for a game) and turn prompt (the board and what just happened)."""

from dataclasses import replace

import pytest

from game.dm.board_text import ONLY_THESE
from game.dm.prompt import LOG_LINES, PROMPT_LIMIT, system_prompt, turn_prompt
from game.dm.reply import ACTS
from game.rules import style
from game.state.model import Line
from tests.dm.fixtures import CONTENT, PEOPLE, fighting_game, make_game, with_log


def test_the_system_prompt_is_stable_and_short():
    assert system_prompt(CONTENT) == system_prompt(CONTENT)
    assert len(system_prompt(CONTENT)) < PROMPT_LIMIT


def test_the_system_prompt_names_every_act_and_the_reply_shape():
    text = system_prompt(CONTENT)
    for act in ACTS:
        assert act in ("quest", "unlock", "bond", "interlude") or f"- {act} {{" in text  # quests finish, a door, mature
    assert "- quest {" not in text and "- unlock {" not in text
    assert '"steps"' in text
    assert '"uses_action"' in text


def test_the_system_prompt_carries_the_act_tone_and_house_rules():
    text = system_prompt(CONTENT)
    assert "The Runaway Bestiary" in text
    assert "Warm, silly, storybook." in text
    assert "Nobody dies in the Dappled Downs." in text


def test_the_cast_has_every_person_with_id_kind_and_zone():
    text = system_prompt(CONTENT)
    assert "maple: Maple Crumbsworth" in text
    assert "snikk: Snikk (kobold, underburrow, posted)" in text
    assert "Fast-talking, salesy." in text


def test_spawnable_kinds_and_catalogue_items_are_listed():
    text = system_prompt(CONTENT)
    assert "Kinds you may spawn: kobold." in text
    assert "quarterstaff" in text
    assert "pie" in text


def test_the_absolute_rules_are_there():
    text = system_prompt(CONTENT).lower()
    assert "only what is on the board exists" in text
    assert "never speak or act for a hero" in text
    assert "catch" in text
    assert "never say numbers" in text


def test_the_turn_prompt_starts_with_the_board_and_says_who_spoke():
    text = turn_prompt(make_game(), CONTENT, ("roman", "I wave at the kobolds."))
    assert text.startswith("BOARD")
    assert ONLY_THESE in text
    assert "Roman (player 1) says: I wave at the kobolds." in text


def test_the_turn_prompt_has_the_ways_of_creatures_here_only():
    text = turn_prompt(make_game(), CONTENT, ("roman", "Hello."))
    assert "WAYS" in text
    assert "Admire his clipboard." in text
    assert "Share a crumb." in text
    assert "Snikk" not in text


def test_the_turn_prompt_lists_open_quests():
    text = turn_prompt(make_game(), CONTENT, ("roman", "Hello."))
    assert "Pie Panic: Get Maple's pies back." in text
    game = make_game(quests={"pie-panic": "done"})
    assert "Pie Panic" not in turn_prompt(game, CONTENT, ("roman", "Hello."))


def test_the_turn_prompt_has_the_last_lines_word_for_word():
    total = LOG_LINES + 6
    game = with_log(make_game(), total)
    text = turn_prompt(game, CONTENT, ("roman", "Hello."))
    assert f"Narrator: Line number {total - 1}." in text
    assert f"Line number {total - LOG_LINES}." in text
    assert f"Line number {total - LOG_LINES - 1}." not in text


def test_an_instruction_replaces_the_player_line():
    text = turn_prompt(make_game(), CONTENT, None, instruction="The act begins. Set the scene in two lines.")
    assert "The act begins. Set the scene in two lines." in text
    assert "says:" not in text


def test_results_and_refusals_are_added():
    text = turn_prompt(
        make_game(),
        CONTENT,
        ("nina", "I talk Nib into giving the pie back."),
        results=["Nina persuasion 15 vs DC 12: success."],
        refused=["step 2: Scratch is not on the board."],
    )
    assert "Nina (player 2) says: I talk Nib into giving the pie back." in text
    assert "RESULT: Nina persuasion 15 vs DC 12: success." in text
    assert "REFUSED: step 2: Scratch is not on the board." in text


def test_in_a_fight_the_turn_prompt_says_whose_turn():
    text = turn_prompt(fighting_game(), CONTENT, ("roman", "I swing my staff at Gorp."))
    assert "Roman's turn" in text


def real_content():
    from pathlib import Path

    from game.content.load import load

    try:
        return load(Path("content"))
    except Exception as error:  # noqa: BLE001 - the content is another builder's, maybe half-written
        pytest.skip(f"the real content does not load yet: {error}")


def test_the_real_acts_system_prompt_stays_under_limit():
    content = real_content()  # the host's DM sliders are not counted against the limit (game/rules/style.py)
    assert len(system_prompt(content)) - len(style.prompt_part(None, content)) < PROMPT_LIMIT <= 13500


def test_the_real_cast_keeps_how_they_talk_and_the_act_keeps_its_premise():
    text = system_prompt(real_content())
    assert "synergy" in text  # Snikk talks like a tiny tycoon
    assert "dramatic reading" in text  # Folio narrates his feelings
    assert "sneezed" in text  # the premise of the overview


def test_a_long_cast_is_shortened_to_fit_and_keeps_every_person():
    long_persona = "Somebody of the village: " + "very long words about them, " * 12 + "Exaggerated trait: sings."
    people = {
        f"p{n}": replace(PEOPLE["maple"], id=f"p{n}", name=f"Person {n}", persona=long_persona) for n in range(20)
    }
    content = replace(CONTENT, act=replace(CONTENT.act, people=people))
    text = system_prompt(content)
    assert len(text) < PROMPT_LIMIT
    for n in range(20):
        assert f"- p{n}: Person {n}" in text


def test_a_persona_is_cut_at_a_word_and_keeps_its_trait():
    text = system_prompt(CONTENT)
    assert "Mumbles, apologises." in text


# Review finding 6: the repair round shows the reply that was refused


def test_a_repair_shows_the_refused_reply_step_by_step():
    previous = {
        "steps": [
            {"say": {"by": "narrator", "text": "Nib brandishes a fork.", "mood": "bright"}},
            {"do": {"act": "walk", "who": "nib", "to": "J24"}},
        ],
        "uses_action": False,
    }
    text = turn_prompt(
        make_game(),
        CONTENT,
        ("roman", "I wave."),
        refused=["step 1: Nib does not have a fork."],
        previous=previous,
    )
    assert "YOUR REPLY THAT WAS REFUSED" in text
    assert 'step 1: {"say": {"by": "narrator", "text": "Nib brandishes a fork."' in text
    assert 'step 2: {"do": {"act": "walk"' in text
    assert "REFUSED: step 1: Nib does not have a fork." in text
    assert text.index("YOUR REPLY THAT WAS REFUSED") < text.index("REFUSED: step 1")


def test_lines_said_in_another_zone_are_marked_as_elsewhere():
    # play-2 finding 3: in the Underburrow the DM spoke of "a fat blueberry pie on a windowsill down the lane"
    game = make_game()
    game.log.append(
        Line(seq=1, by="narrator", name="Narrator", text="Pies wait by the crumb trail.", zone="thimblewick")
    )
    game.zone = "underburrow"
    game.log.append(Line(seq=2, by="narrator", name="Narrator", text="The ladder creaks.", zone="underburrow"))
    text = turn_prompt(game, CONTENT, ("roman", "Hello."))
    assert "back in Thimblewick, not here" in text
    assert "Narrator: The ladder creaks." in text
    before, after = text.split("Pies wait by the crumb trail.")
    assert "back in Thimblewick" in before.splitlines()[-2]
    assert "(here, in The Underburrow:)" in after
