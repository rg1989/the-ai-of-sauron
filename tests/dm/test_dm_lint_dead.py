"""The death rule of a slay act (game/dm/lint_dead.py), the twin of the capture rule: a narrator line that tells a
figure on the board here as dead, dying, slain, destroyed or laid to rest while it still stands is refused; the
attack or catch step that ends it comes first. The dead of the story's past (a husband, the churchyard) pass: only a
figure standing in this zone counts. A catch act has no such rule."""

from dataclasses import replace

from game.dm.fake import FakeBrain
from game.dm.lint import lint
from game.dm.reply import Say
from game.dm.turn import answer
from tests.dm.fixtures import CONTENT, has, make_game
from tests.dm.test_turn import do, reply, say
from tests.table.act_rules import slay_content, stage_of

SLAY = replace(CONTENT, act=replace(CONTENT.act, defeat="slay", house_rules=("Death is real here.",)))
NOT_DEAD = "Nib is not dead"


def slay_narrate(text, game=None):
    return lint(Say("narrator", text), game or make_game(), SLAY)


def test_a_death_told_of_a_figure_still_standing_is_refused():
    for line in (
        "Nib falls dead.",
        "Nib is dead.",
        "Nib dies.",
        "Nib dies at Roman's feet.",
        "Nib is slain.",
        "Nib is destroyed!",
        "Nib is laid to rest.",
        "Nib lies dead on the cobbles.",
        "Nib drops dead.",
        "Nib crumbles to dust.",
        "Nib's dead!",
        "Roman slays Nib.",
        "Roman's staff kills Nib.",
        "Nina lays Nib to rest.",
        "Nib and Gorp are dead.",
    ):
        assert has(slay_narrate(line), NOT_DEAD), line


def test_the_reason_says_what_comes_first():
    found = [p for p in slay_narrate("Nib falls dead.") if NOT_DEAD in p]
    assert found == [
        "Nib is not dead: they still stand on the board. Tell a death only after the attack or catch step that ends "
        "them, or leave it out."
    ]


def test_a_hero_is_never_told_dead():
    assert has(slay_narrate("Roman dies."), "Roman is not dead")


def test_the_dead_of_the_past_and_of_elsewhere_pass():
    for line in (
        "Gorp weeps: his brother died in the mine.",
        "The dead lie quiet in the churchyard.",
        "Nib's dead wife watches from the portrait.",
        "Nib speaks of Penny, who died long ago.",
        "Nib swears he would rather die than give the pies back.",
        "Gorp says Nib is a dead loss at cards.",
    ):
        assert not has(slay_narrate(line), "is not dead"), line


def test_a_figure_that_is_slain_or_at_rest_may_be_told_so():
    game = make_game()
    game.figures["nib"].status = "slain"
    game.figures["gorp"].status = "rested"
    assert slay_narrate("Nib falls dead. Gorp is laid to rest.", game) == []


def test_a_catch_act_has_no_death_rule():
    assert not has(lint(Say("narrator", "Nib falls dead."), make_game(), CONTENT), "is not dead")


def test_in_a_reply_the_catch_step_comes_first_then_the_line():
    content = slay_content()
    before = stage_of(content)
    told_first = FakeBrain(
        reply(say("narrator", "Nib is laid to rest."), do("catch", who="nib", how="befriend")),
        reply(do("catch", who="nib", how="befriend"), say("narrator", "Nib is laid to rest.")),
    )
    answer(before, content, told_first, "roman", "I speak Nib's true name.")
    assert "REFUSED: step 1: Nib is not dead" in told_first.calls[1][1]
    after = stage_of(content)
    in_order = FakeBrain(reply(do("catch", who="nib", how="befriend"), say("narrator", "Nib is laid to rest.")))
    out = answer(after, content, in_order, "roman", "I speak Nib's true name.")
    assert out.calls == 1 and after.game.figures["nib"].status == "rested"
