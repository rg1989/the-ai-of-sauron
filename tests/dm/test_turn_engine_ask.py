"""When the engine asks only for narration (a creature's turn, an aftermath, a cutscene beat), acts in the reply are
dropped without a second brain call (a repair round cost about 5 s live); emotes stay, and so do the lines."""

from game.dm.fake import FakeBrain
from game.dm.turn import answer
from tests.table.real_world import kinds_of, real_content, real_stage


def test_acts_in_an_engine_ask_are_dropped_with_no_repair_call():
    stage = real_stage()
    brain = FakeBrain(
        {
            "steps": [
                {"say": {"by": "narrator", "text": "Gorp claws at Roman and misses.", "mood": "quick"}},
                {"do": {"act": "walk", "who": "gorp", "to": "J24"}},
                {"do": {"act": "attack", "by": "roman", "target": "gorp"}},
                {"do": {"act": "emote", "who": "nib", "emote": "laugh"}},
                {"say": {"by": "nib", "text": "Ha! Too slow!", "mood": "squeaky"}},
            ],
            "uses_action": False,
        }
    )
    out = answer(stage, real_content(), brain, None, None, "Tell what Gorp did in one line.")
    assert out.calls == 1 and not out.failed
    assert kinds_of(out.events) == ["line", "emote", "line"]
    assert stage.game.figures["gorp"].cell == real_stage().game.figures["gorp"].cell
    assert out.dropped == []


def test_a_malformed_act_in_an_engine_ask_is_dropped_too():
    stage = real_stage()
    brain = FakeBrain(
        {
            "steps": [
                {"say": {"by": "narrator", "text": "The dust settles.", "mood": "calm"}},
                {"do": {"act": "spawn"}},
            ],
            "uses_action": False,
        }
    )
    out = answer(stage, real_content(), brain, None, None, "Tell the aftermath.")
    assert out.calls == 1 and kinds_of(out.events) == ["line"]
