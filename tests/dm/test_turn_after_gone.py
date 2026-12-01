"""Lines after a figure is gone (docs/notes/last-look.md piece 5). In the crypt the DM caught Lady Sabine after a
bargain and gave her two more lines in the same reply; they were refused, the repair ran, an act of hers cut the
reply there, and the `quest` step after it never ran. Now the say steps (and the acts) of a figure that an earlier
step of the same reply ended (caught, slain or rested) are dropped and logged, every other step is kept, and no
repair round is spent on them."""

import logging

from game.dm.fake import FakeBrain
from game.dm.turn import answer
from tests.dm.test_turn import do, reply, say
from tests.table.act_rules import slay_content, stage_of
from tests.table.real_world import kinds_of, real_content, real_stage


def test_lines_of_a_figure_caught_earlier_in_the_reply_are_dropped_and_the_rest_kept(caplog):
    stage = real_stage()
    brain = FakeBrain(
        reply(
            say("gorp", "For me? Thank you!", "soft"),
            do("catch", who="gorp", how="befriend"),
            say("gorp", "Gorp will remember you!", "soft"),
            do("emote", who="gorp", emote="wave"),
            say("narrator", "The crumbs scatter where Gorp stood."),
            do("emote", who="nina", emote="wave"),
        )
    )
    with caplog.at_level(logging.INFO, logger="game.dm.turn"):
        out = answer(stage, real_content(), brain, "nina", "I offer Gorp a crumb.")
    assert out.calls == 1 and out.dropped == []
    assert kinds_of(out.events) == ["line", "drop", "burst", "line", "emote"]
    lines = [e for e in out.events if e["kind"] == "line"]
    assert [e["by"] for e in lines] == ["gorp", "narrator"]
    assert out.events[-1]["who"] == "nina"
    assert "step 3: a line by gorp dropped: an earlier step of this reply ended them" in caplog.text
    assert "step 4: emote by gorp dropped: an earlier step of this reply ended them" in caplog.text


def test_a_name_in_by_counts_as_the_figure():
    stage = real_stage()
    brain = FakeBrain(
        reply(
            do("catch", who="gorp", how="befriend"),
            say("Gorp", "Bye bye!"),
            say("narrator", "Gorp is gone."),
        )
    )
    out = answer(stage, real_content(), brain, "nina", "I offer Gorp a crumb.")
    assert out.calls == 1
    assert [e["by"] for e in out.events if e["kind"] == "line"] == ["narrator"]


def test_a_slay_act_s_rested_creature_loses_its_lines_and_the_step_after_runs():
    content = slay_content()
    stage = stage_of(content)
    brain = FakeBrain(
        reply(
            do("catch", who="gorp", how="trick"),
            say("gorp", "You have not seen the last of me."),
            say("narrator", "Where Gorp stood there is only snow."),
            do("emote", who="roman", emote="yes"),
        )
    )
    out = answer(stage, content, brain, "roman", "I tell Gorp the pies are cursed.")
    assert out.calls == 1 and out.dropped == []
    assert stage.game.figures["gorp"].status == "rested"
    assert [e["by"] for e in out.events if e["kind"] == "line"] == ["narrator"]
    assert kinds_of(out.events)[-1] == "emote" and out.events[-1]["who"] == "roman"


def test_a_line_by_someone_gone_before_the_reply_is_still_repaired():
    stage = real_stage()
    first = FakeBrain(reply(do("catch", who="gorp", how="befriend")))
    answer(stage, real_content(), first, "nina", "I offer Gorp a crumb.")
    brain = FakeBrain(reply(say("gorp", "I'm back!")), reply(say("nib", "Gorp's gone.")))
    out = answer(stage, real_content(), brain, "roman", "Where did Gorp go?")
    assert out.calls == 2  # not this reply's doing: the repair round shows it to the brain, as before
    assert [e["by"] for e in out.events if e["kind"] == "line"] == ["nib"]
