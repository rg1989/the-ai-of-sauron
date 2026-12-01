"""What the DM is told about a beaten creature comes from the act's defeat mode (game/rules/defeat.py): the catch
act's contract line, the BOARD's "not here any more" list, the lint of the gone and of a capture told too soon, the
end of the turn prompt. A catch act reads exactly as before; a slay act says nothing of pages."""

from dataclasses import replace

from game.dm.board_text import board_text
from game.dm.lint import lint
from game.dm.prompt import system_prompt, turn_prompt
from game.dm.reply import Say
from tests.dm.fixtures import CONTENT, has, make_game, narrate

SLAY = replace(
    CONTENT,
    act=replace(CONTENT.act, defeat="slay", house_rules=("Death is real here. A creature at 0 HP is slain.",)),
)


def slay_narrate(text, game):
    return lint(Say("narrator", text), game, SLAY)


def test_the_catch_line_of_a_catch_act_is_as_before():
    text = system_prompt(CONTENT)
    assert "- catch {who, how}: befriend or trick (beat: by damage)." in text
    assert "A hero doing a creature's WAY on purpose catches it in that same reply" in text


def test_the_catch_line_of_a_slay_act_lays_to_rest_or_tricks():
    text = system_prompt(SLAY)
    assert "- catch {who, how}: lay it to rest (by its name and what it left undone" in text
    assert "befriend or trick (beat: by damage)" not in text
    assert "ends it (catch) in that same reply" in text and "catches it in that same reply" not in text


def test_the_turn_prompt_ends_on_the_mode_s_words():
    assert "a caught creature is gone at once." in turn_prompt(make_game(), CONTENT, None)
    end = turn_prompt(make_game(), SLAY, None)
    assert "a slain creature or one at rest is gone at once." in end and "caught" not in end.splitlines()[-1]


def test_the_board_tells_a_slain_and_a_rested_creature_as_gone_for_good():
    game = make_game()
    game.figures["nib"].status = "slain"
    game.figures["gorp"].status = "rested"
    lines = board_text(game, SLAY).splitlines()
    nib = next(row for row in lines if row.startswith("- Nib"))
    gorp = next(row for row in lines if row.startswith("- Gorp"))
    assert "dead" in nib and "Gone for good" in nib and "page" not in nib
    assert "at rest" in gorp and "Gone for good" in gorp


def test_a_slain_creature_may_fall_but_never_acts_again():
    game = make_game()
    game.figures["nib"].status = "slain"
    assert slay_narrate("Nib falls and lies still.", game) == []
    assert has(slay_narrate("Roman, Nina, shall Nib lead you on to the stash?", game), "Nib is dead")


def test_a_rested_creature_may_fade_but_never_acts_again():
    game = make_game()
    game.figures["gorp"].status = "rested"
    assert slay_narrate("Gorp sighs, smiles once and fades.", game) == []
    assert has(slay_narrate("Gorp waits by the well for you.", game), "Gorp is at rest")


def test_a_caught_creature_is_linted_as_before():
    game = make_game()
    game.figures["nib"].status = "caught"
    assert has(narrate("Roman, Nina, shall Nib lead you on to the stash?", game), "Nib was caught")


def test_a_burst_into_pages_in_a_slay_act_is_refused_with_its_own_words():
    problems = slay_narrate("Nib bursts into a flurry of paper pages.", make_game())
    assert has(problems, "Nothing bursts into pages in this story")
