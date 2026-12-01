"""Pass words: does the player end their turn? Checked by code before the DM sees the message."""

import pytest

from game.table.passing import is_pass

PASSES = [
    "I pass",
    "pass",
    "Pass.",
    "I pass my turn",
    "I pass my turn.",
    "I'm passing my turn to Nina",
    "I am passing my turn to Nina.",
    "pass my turn to Roman",
    "I skip my turn",
    "skip",
    "Skip!",
    "skip my turn",
    "end turn",
    "End my turn.",
    "I end my turn",
    "end of my turn",
    "End of turn.",
    "I'm done",
    "I am done.",
    "done",
    "Done!",
    "that's it",
    "That's all.",
    "that's all for me",
    "my turn is over",
    "My turn is done.",
    "next",
    "Next, please.",
    "nothing, go on",
    "Nothing.",
    "I do nothing",
    "I do nothing this turn.",
    "I wait",
    "I wait.",
    "I'll wait.",
    "Ok, I pass.",
    "I’m done",
    "  I PASS MY TURN  ",
    "I pass on my turn",
    "I'm done for now",
    "I'm done with my turn.",
    "done with my turn",
    "I'm finished.",
    "I am finished with my turn",
    "End turn please",
    "end my turn, please",
    "uh, I pass",
    "Um, I pass.",
    "er I pass",
]

NOT_PASSES = [
    "I pass the pie to Nina",
    "pass me the pie",
    "I pass the pie to Nina and then I'm done",
    "I skip over the puddle",
    "I'm done talking to you, die!",
    "done with this kobold, I hit him",
    "I wait for Nib to come closer and then strike",
    "I hit Nib with my staff",
    "next I hit Gorp",
    "I'm done waiting, I charge!",
    "That's it, I attack!",
    "nothing will stop me",
    "go on",
    "",
    "I pass by the old well",
    "I end this kobold's career",
    "Wait!",
    "wait",
    "Wait, I want to hit him first",
    "Nothing!",
    "I'm finished with you, kobold!",
]


@pytest.mark.parametrize("text", PASSES)
def test_pass_words_end_the_turn(text):
    assert is_pass(text) is True


@pytest.mark.parametrize("text", NOT_PASSES)
def test_other_words_do_not(text):
    assert is_pass(text) is False
