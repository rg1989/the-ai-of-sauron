"""The DM's style sliders (game/rules/style.py; owner, 2026-11-23: "add some sliders so I could adjust how my DM
would behave"): eight sliders of five steps, the act's defaults, the adult slider's top two steps only in an act
rated for adults, and the scenes level following the adult slider."""

from dataclasses import replace

from game.rules import style
from tests.table.mature_act import mature_content, mature_stage
from tests.table.real_world import real_content, real_game

IDS = ("permissive", "adult", "evil", "gore", "guidance", "humour", "detail", "crude")


def test_eight_sliders_of_five_named_steps_each_with_a_line_for_the_dm():
    assert tuple(s.id for s in style.SLIDERS) == IDS
    for slider in style.SLIDERS:
        assert len(slider.steps) == 5 and len(slider.says) == 5 and 0 <= slider.default <= 4
        assert all(step and line for step, line in zip(slider.steps, slider.says, strict=True))


def test_a_game_takes_the_act_s_defaults_then_the_host_s_choice():
    content = real_content()
    game = real_game()
    assert style.level_of(game, content, "gore") == content.act.style["gore"]
    game.style["gore"] = 4
    assert style.level_of(game, content, "gore") == 4
    plain = replace(content, act=replace(content.act, style=None))
    assert style.level_of(real_game(), plain, "guidance") == style.slider("guidance").default


def test_the_adult_slider_tops_at_romance_unless_the_act_is_rated_for_adults():
    assert style.top(real_content(), "adult") == 2
    assert style.top(mature_content(), "adult") == 4
    assert style.top(real_content(), "gore") == 4


def test_in_a_mature_act_the_adult_slider_and_the_scenes_level_agree():
    stage = mature_stage()
    game, content = stage.game, stage.content
    game.heat = "explicit"  # an older save, or the scenes set before the sliders
    assert style.level_of(game, content, "adult") == 4
    style.choose(game, content, "adult", 3)
    assert game.heat == "veiled" and style.level_of(game, content, "adult") == 3
    style.choose(game, content, "adult", 4)
    assert game.heat == "explicit"


def test_the_snapshot_block_lists_each_slider_with_its_level_top_and_steps():
    content = real_content()
    block = style.block(real_game(), content)
    assert [s["id"] for s in block["sliders"]] == list(IDS)
    adult = next(s for s in block["sliders"] if s["id"] == "adult")
    assert adult["top"] == 2 and adult["steps"][:3] == list(style.slider("adult").steps[:3])
    assert all(s["name"] and 0 <= s["level"] <= s["top"] for s in block["sliders"])


def test_the_dm_is_told_each_slider_at_its_step_and_the_floor_that_never_moves():
    content = real_content()
    game = real_game()
    game.style["gore"] = 4
    text = style.prompt_part(game, content)
    assert text.startswith("DM STYLE")
    assert style.slider("gore").says[4] in text
    assert style.slider("evil").says[style.level_of(game, content, "evil")] in text
    assert style.FLOOR in text


def test_patience_is_off_at_the_top_of_permissiveness_and_stricter_at_its_bottom():
    content = real_content()
    game = real_game()
    for level, scores in ((4, (0, 0, 0, 0)), (3, (0, 0, 1, 2)), (2, (0, 1, 2, 3)), (0, (0, 2, 3, 3))):
        game.style["permissive"] = level
        assert tuple(style.judged(game, content, s) for s in range(4)) == scores
    game.style["permissive"] = 4
    assert style.patience_off(game, content)


def test_each_turn_repeats_the_sliders_as_an_order_for_this_reply():
    """On live GLM the system part alone lost to the act's tone ("silly, foul, terse" came back grave, clean and
    long): as with the mature scenes, the turn prompt tells them again, as an order."""
    from game.dm.prompt import turn_prompt

    content = real_content()
    game = real_game()
    game.style["humour"] = 4
    text = turn_prompt(game, content, ("roman", "Hello, Nib"))
    part = style.turn_part(game, content)
    assert part.startswith("STYLE FOR THIS REPLY") and part in text
    assert style.slider("humour").says[4] in part
    assert text.index(part) > text.index("Hello, Nib")


def test_humour_says_it_beats_the_story_s_own_tone_at_both_ends():
    """On live GLM, Silly stayed grave in Karnholt, whose tone says "Serious, never comic": the line itself says the
    slider wins over such a tone (and Grave over a comic one)."""
    says = style.slider("humour").says
    assert all("even where the story's tone says serious or never comic" in line for line in says[3:])
    assert "even where the story's tone is comic" in says[0]


def test_evil_moves_how_people_are_told_to_feel_about_the_party():
    """GLM kept people mild at Cruel from words alone; the BOARD's feelings it follows: Cruel tells everyone two steps
    colder (a person with no view yet counts as neutral), Kind one step warmer, the steps between change nothing."""
    from game.dm.prompt import _feels_part

    content, game = real_content(), real_game({"roman": "W23", "nina": "Y23"})  # beside Maple
    game.figures["maple"].feels = 3
    game.style["evil"] = 4
    assert style.felt(game, content, game.figures["maple"].feels) == 1
    assert style.felt(game, content, None) == 0
    assert "Maple Crumbsworth feels: dislikes the party" in _feels_part(game, content)
    game.style["evil"] = 0
    assert style.felt(game, content, 4) == 4 and style.felt(game, content, None) == 3
    game.style["evil"] = 2
    assert style.felt(game, content, None) is None and style.felt(game, content, 3) == 3
