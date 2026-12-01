"""Narration may not tell what the board does not show (play-2): a capture that did not happen (hand [113]: Nib
"collapses into a flutter of paper that flies home into Folio's pages" while he stood at 1 HP), or a figure at full
health told as hurt (hand [71], [105]: "Gorp looks wobbly already, one good whack from sleepy" at 5 of 5)."""

import pytest

from tests.dm.fixtures import fighting_game, has, narrate

CAPTURES = [
    "Whack! Nib staggers into the birdcage, drops his pie, and collapses into a flutter of paper that flies home "
    "into Folio's pages.",
    "Nib bursts into pages!",
    "Gorp dissolves into a flurry of paper.",
    "Nib flutters home to the book.",
]


@pytest.mark.parametrize("text", CAPTURES)
def test_a_capture_told_of_a_creature_still_standing_is_refused(text):
    assert has(narrate(text, fighting_game()), "is not caught")


def test_a_capture_told_after_the_catch_passes():
    game = fighting_game()
    game.figures["nib"].status = "caught"
    assert not has(narrate("Nib bursts into pages that flutter home to Folio.", game), "is not caught")


@pytest.mark.parametrize(
    "text",
    [
        "Nib bursts out laughing.",
        "Folio's pages flutter with glee.",
        "Gorp flies at Roman, claws first.",
    ],
)
def test_words_that_only_look_like_a_capture_pass(text):
    assert not has(narrate(text, fighting_game()), "is not caught")


HURT = [
    "The storyteller mustn't count beans aloud — but Gorp looks wobbly already, one good whack from sleepy.",
    "Roman gathers another wee scratch on top of the first — and Gorp still looks one good knock from sleepy.",
    "Gorp is battered and barely standing.",
    "Nib is on his last legs.",
]


@pytest.mark.parametrize("text", HURT)
def test_a_figure_at_full_health_told_as_hurt_is_refused(text):
    assert has(narrate(text, fighting_game()), "is unhurt")


def test_a_hurt_figure_may_be_told_as_hurt():
    game = fighting_game()
    game.figures["gorp"].hp = 2
    assert not has(narrate("Gorp looks wobbly, one good whack from sleepy.", game), "is unhurt")


def test_the_nearest_name_before_the_hurt_word_is_the_one_told_as_hurt():
    game = fighting_game()
    game.figures["gorp"].hp = 1
    assert not has(narrate("Roman whacks Gorp, who wobbles and looks battered.", game), "is unhurt")


def test_a_pronoun_between_the_name_and_the_words_tells_of_someone_else():
    assert not has(narrate("Nina, they are small, wobbly and holding your dessert."), "is unhurt")


# play-3 hand [210]: Nina said "I cast healing word on Roman"; the reply had no attack step, yet the narrator said
# "golden light stitches Roman back to his feet". Roman stayed down at 0 HP.
RISEN = [
    "Nina's lute hums a warm little chord, and golden light stitches Roman back to his feet.",
    "Roman blinks, healed, and stands up again.",
    "Warm light heals Roman.",
    "Roman's wounds close and he springs up.",
]


def downed_game():
    game = fighting_game()
    roman = game.figures["roman"]
    roman.hp, roman.down = 0, True
    return game


@pytest.mark.parametrize("text", RISEN)
def test_a_down_hero_told_as_healed_or_up_is_refused(text):
    assert has(narrate(text, downed_game()), "is down")


def test_a_hero_up_again_after_the_heal_may_be_told_up():
    assert not has(narrate("Golden light stitches Roman back to his feet.", fighting_game()), "is down")


def test_a_down_hero_may_be_told_as_down():
    assert not has(narrate("Roman lies still, little stars over his head.", downed_game()), "is down")


# play-3 slice [150]: "the three scramble back to their little bridge, leaving the heroes alone" while Gorp stood
# there with a red ring, and then attacked.
ALONE = [
    "The three scramble back to their bridge, leaving the heroes alone with the glittering dark.",
    "The heroes are alone at last.",
    "The coast is clear, and the heroes stand alone.",
    # fix-3 s1 [145], from the toll-gate beat, while Gorp stood by the ladder (he then attacked)
    "The three hurry back to their rickety bridge, leaving the two of you in the glittering dark.",
    "The heroes are on their own in the glittering dark.",
]


@pytest.mark.parametrize("text", ALONE)
def test_the_heroes_told_alone_while_a_foe_stands_here_is_refused(text):
    assert has(narrate(text, fighting_game()), "still stands here")


def test_the_heroes_may_be_alone_when_no_foe_is_left():
    game = fighting_game()
    for fid in ("nib", "gorp"):
        game.figures[fid].status = "caught"
    assert not has(narrate("The heroes are alone at last.", game), "still stands here")


def test_leaving_the_heroes_something_is_not_leaving_them_alone():
    assert not has(narrate("Nib flees, leaving them a squashed pie.", fighting_game()), "still stands here")


def test_a_heal_told_of_a_hurt_figure_needs_a_heal_in_this_answer():
    from game.dm.lint import lint
    from game.dm.reply import Say
    from tests.dm.fixtures import CONTENT

    game = fighting_game()
    game.figures["roman"].hp = 5
    line = Say("narrator", "Golden light settles over Roman, and the scratches on his hand close up.")
    assert has(lint(line, game, CONTENT, hp_before={"roman": 5}), "was not healed")
    game.figures["roman"].hp = 9
    assert not has(lint(line, game, CONTENT, hp_before={"roman": 5}), "was not healed")
    assert not has(lint(Say("narrator", "Nina heals Roman."), game, CONTENT, hp_before={"roman": 5}), "not healed")


def test_healthy_standing_and_climbing_pass_even_with_hp_before():
    from game.dm.lint import lint
    from game.dm.reply import Say
    from tests.dm.fixtures import CONTENT

    game = fighting_game()
    hp = {"roman": game.figures["roman"].hp}
    assert not has(
        lint(Say("narrator", "Roman stands up and looks around."), game, CONTENT, hp_before=hp), "not healed"
    )
    assert not has(lint(Say("narrator", "Roman climbs up onto the barrel."), game, CONTENT, hp_before=hp), "not healed")


def test_rising_from_zero_hp_without_healing_is_still_refused_with_hp_before():
    from game.dm.lint import lint
    from game.dm.reply import Say
    from tests.dm.fixtures import CONTENT

    game = downed_game()
    assert has(lint(Say("narrator", "Roman stands up."), game, CONTENT, hp_before={"roman": 0}), "was not healed")


def test_contraction_told_as_hurt_at_full_health_is_refused():
    assert has(narrate("Roman's battered and bruised.", fighting_game()), "is unhurt")
