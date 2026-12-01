"""One DM answer with the real content (docs/integration.md section 5): a scripted brain's replies are tried on a
copy, refused steps are repaired once, and only what passed reaches the events. Roman and Nina in Well Lane beside
Nib (two pies) and Gorp (a pie)."""

import json

from game.dm.fake import FakeBrain
from game.dm.turn import answer
from tests.rules.boards import Dice
from tests.table.real_world import kinds_of, real_content, real_stage

ROMAN_FIRST = (10, 5, 5, 5)  # initiative when a blow starts the fight: Roman opens


def say(by: str, text: str, mood: str = "") -> dict:
    return {"say": {"by": by, "text": text, "mood": mood}}


def do(act: str, **fields) -> dict:
    return {"do": {"act": act, **fields}}


def reply(*steps, uses_action: bool = False) -> dict:
    return {"steps": list(steps), "uses_action": uses_action}


def test_roman_swings_at_nib_a_roll_a_hit_and_a_pie_on_nibs_square():
    stage = real_stage(Dice(*ROMAN_FIRST, 15, 5))
    brain = FakeBrain(reply(say("narrator", "Roman swings at Nib!", "bright"), do("attack", by="roman", target="nib")))
    out = answer(stage, real_content(), brain, "roman", "I swing my staff at Nib!")
    assert kinds_of(out.events) == ["line", "turn", "roll", "attack", "hit", "drop"]
    roll, hit, drop = out.events[2], out.events[4], out.events[5]
    assert roll["ok"] is True and hit["who"] == "nib"
    pie = drop["state"]["ground"][0]
    assert pie["item"] == "pie" and pie["cell"] == [10, 22]
    assert out.calls == 1 and out.used_action is True
    assert stage.game.fight is not None and stage.game.figures["nib"].hp == 1


def test_a_line_by_scratch_is_refused_repaired_and_never_reaches_the_events():
    stage = real_stage()
    brain = FakeBrain(
        reply(say("scratch", "Oi! Pies for everyone!")),
        reply(say("nib", "Nobody saw anything!", "squeaky")),
    )
    out = answer(stage, real_content(), brain, "roman", "Who goes there?")
    assert out.calls == 2
    assert "REFUSED: step 1:" in brain.calls[1][1]
    assert [e["by"] for e in out.events] == ["nib"]
    assert "scratch" not in json.dumps(out.events).lower()


def test_a_reply_that_gives_nib_sunglasses_is_refused():
    stage = real_stage()
    brain = FakeBrain(
        reply(
            say("narrator", "Nib pushes his sunglasses up his snout."),
            do("give", item="sunglasses", **{"from": "maple"}, to="nib"),
        ),
        reply(say("narrator", "Nib squints at the heroes.")),
    )
    out = answer(stage, real_content(), brain, "roman", "What is Nib wearing?")
    refused = brain.calls[1][1]
    assert "REFUSED: step 1:" in refused and "REFUSED: step 2:" in refused
    assert [e["text"] for e in out.events] == ["Nib squints at the heroes."]
    assert "sunglasses" not in json.dumps(out.events)
    assert stage.game.figures["nib"].holds["right"].item == "pie"


def test_a_spawned_kobold_may_speak_at_once_and_stands_on_the_board():
    stage = real_stage()
    brain = FakeBrain(
        reply(
            do("spawn", kind="kobold", name="Scratch", near="roman", side="neutral"),
            say("scratch", "Oi! Who wants a guide?", "eager"),
        )
    )
    out = answer(stage, real_content(), brain, "roman", "Is anyone else here?")
    assert kinds_of(out.events) == ["spawn", "line"] and out.calls == 1
    assert "scratch" in [f["id"] for f in out.events[0]["state"]["figures"]]
    assert stage.game.figures["scratch"].status == "here"


def test_a_hired_guide_joins_the_party_and_goes_down_the_well_with_it():
    stage = real_stage(heroes={"roman": "J24", "nina": "I24"})
    brain = FakeBrain(
        reply(
            do("spawn", kind="kobold", name="Scratch", near="roman", side="neutral"),
            do("join_party", who="scratch"),
            do("travel", exit="the old well"),
            say("narrator", "This line comes after the travel and is never told."),
        )
    )
    out = answer(stage, real_content(), brain, "roman", "We hire Scratch and climb down the well.")
    assert kinds_of(out.events) == ["spawn", "join_party", "travel"]
    assert "scratch" in out.events[2]["who"] and out.travelled is True
    assert stage.game.zone == "underburrow" and stage.game.figures["scratch"].zone == "underburrow"


def test_a_befriend_catch_bursts_gorp_and_adds_the_kobold_page_once():
    stage = real_stage()
    content = real_content()
    first = FakeBrain(reply(say("gorp", "For me? Thank you!", "soft"), do("catch", who="gorp", how="befriend")))
    out = answer(stage, content, first, "nina", "I offer Gorp a crumb.")
    assert kinds_of(out.events) == ["line", "drop", "burst"]
    assert "gorp" not in [f["id"] for f in out.events[2]["state"]["figures"]]
    assert stage.game.pages == ["kobold"]
    second = FakeBrain(reply(do("catch", who="nib", how="trick")))
    answer(stage, content, second, "roman", "I tell Nib the pies are cursed.")
    assert stage.game.pages == ["kobold"]


def test_a_check_hop_rolls_and_asks_again_with_the_result():
    stage = real_stage(Dice(10))
    brain = FakeBrain(
        reply(
            say("narrator", "Nina leans in."),
            do("check", who="nina", skill="persuasion", dc=12, why="talk Nib out of a pie"),
            say("nib", "This line is after the check and is dropped by the parse."),
        ),
        reply(say("nib", "Fine! Take it!", "huffy"), do("give", item="pie", **{"from": "nib"}, to="nina")),
    )
    out = answer(stage, real_content(), brain, "nina", "I ask Nib nicely for a pie.")
    assert "RESULT: Nina persuasion 15 vs DC 12: success." in brain.calls[1][1]
    assert "Nina leans in." in brain.calls[1][1]  # the first part of the answer is in the last lines
    assert kinds_of(out.events) == ["line", "roll", "line", "give"]
    assert out.calls == 2
    assert stage.game.figures["nina"].holds["left"].item == "pie"


def test_a_repair_round_does_not_reroll_the_dice_of_an_earlier_attack():
    import random

    rng = random.Random(42)
    stage = real_stage(rng)
    # First reply: valid attack (rolls dice), then a say that fails lint (sunglasses).
    # Repair reply: same attack, clean say. Must keep the exact same rolls as the first attempt!
    rng_check = random.Random(42)
    ref = real_stage(rng_check)
    expected = answer(
        ref,
        real_content(),
        FakeBrain(reply(do("attack", by="roman", target="nib"), say("narrator", "Roman swings cleanly."))),
        "roman",
        "I swing my staff at Nib!",
    )
    brain = FakeBrain(
        reply(do("attack", by="roman", target="nib"), say("narrator", "Nib adjusts his sunglasses.")),
        reply(do("attack", by="roman", target="nib"), say("narrator", "Roman swings cleanly.")),
    )
    out = answer(stage, real_content(), brain, "roman", "I swing my staff at Nib!")
    assert out.calls == 2
    rolls_got = [(e["dice"], e["total"]) for e in out.events if e["kind"] == "roll"]
    rolls_exp = [(e["dice"], e["total"]) for e in expected.events if e["kind"] == "roll"]
    assert rolls_got == rolls_exp
    assert stage.game.figures["nib"].hp == ref.game.figures["nib"].hp
