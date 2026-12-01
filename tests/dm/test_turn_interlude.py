"""An interlude in a whole DM answer (docs/notes/mature.md, point 6): the reply's lines after the interlude act play
between its open beat and its close beat, which comes after the reply's last line; inside it the narrator may tell
undress and a bed, which the held-and-worn rule refuses outside it; every other thing word is refused as before."""

from game.dm.fake import FakeBrain
from game.dm.lint import lint
from game.dm.reply import Say
from game.dm.turn import answer
from game.state import romance
from tests.table.mature_act import mature_stage

UNDRESS = "Maple Crumbsworth slips her robe from her shoulders and lets her ribbon fall onto the bed."


def say(text: str) -> dict:
    return {"say": {"by": "narrator", "text": text, "mood": ""}}


def do(act: str, **fields) -> dict:
    return {"do": {"act": act, **fields}}


def reply(*steps) -> dict:
    return {"steps": list(steps), "uses_action": False}


def lovers():
    stage = mature_stage()
    romance.set_bond(stage.game, "roman", "maple", "lover")
    return stage


def test_the_lines_after_the_act_play_inside_the_interlude():
    stage = lovers()
    brain = FakeBrain(
        reply(
            say("Maple smiles and takes the candle from the sill."),
            do("interlude", hero="roman", **{"with": ["maple"]}),
            say(UNDRESS),
            say("Much later, the town bell rings."),
        )
    )
    outcome = answer(stage, stage.content, brain, "roman", "I follow Maple upstairs.")
    shown = [(e["kind"], e.get("what"), e.get("on"), e.get("text", "")[:12]) for e in outcome.events]
    assert shown == [
        ("line", None, None, "Maple smiles"),
        ("state", "interlude", True, ""),
        ("line", None, None, UNDRESS[:12]),
        ("line", None, None, "Much later, "),
        ("state", "interlude", False, ""),
    ]
    assert stage.game.interlude is None and outcome.dropped == []
    assert len(brain.calls) == 1  # nothing to repair


def test_outside_an_interlude_undress_is_refused_as_before():
    stage = lovers()
    problems = lint(Say("narrator", UNDRESS), stage.game, stage.content)
    assert problems == ["Maple Crumbsworth does not have a robe: tell only what the BOARD says they show."]


def test_inside_an_interlude_other_things_are_still_refused():
    stage = lovers()
    stage.game.interlude = {"hero": "roman", "with": ["maple"], "card": "interlude-inn-room"}
    assert lint(Say("narrator", UNDRESS), stage.game, stage.content) == []
    sword = lint(Say("narrator", "Maple Crumbsworth draws a sword from under the pillow."), stage.game, stage.content)
    assert sword == ["Maple Crumbsworth does not have a sword: tell only what the BOARD says they show."]


def test_a_refused_interlude_is_repaired_like_any_act():
    stage = mature_stage()  # Maple is a stranger: no interlude yet
    brain = FakeBrain(
        reply(do("interlude", hero="roman", **{"with": ["maple"]}), say("They go upstairs.")),
        reply(say("Maple laughs and says she hardly knows him.")),
    )
    outcome = answer(stage, stage.content, brain, "roman", "I kiss Maple.")
    assert "an interlude needs lover" in brain.calls[1][1]
    assert [e["kind"] for e in outcome.events] == ["line"] and stage.game.interlude is None
