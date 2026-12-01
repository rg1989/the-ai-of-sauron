"""A player's "no" ends an interlude; a passing negative about something else does not (game/dm/acts/refusal_words.py,
docs/notes/last-look.md piece 4). In the play of package Q2 "No secrets asked tonight, and no teeth" and "I take her
cold hand in mine and do not flinch" were both read as a refusal. When in doubt it is a refusal: the rule protects
a player.
"""

import pytest

from game.dm import acts
from game.dm.acts.base import Ctx
from game.dm.acts.refusal_words import refuses
from game.state import romance
from game.table.refusal import Refused
from tests.table.mature_act import mature_stage

REFUSALS = [
    "No.",
    "no",
    "No, Sabine. Not like this.",
    "Stop.",
    "Stop it, please.",
    "Don't.",
    "Don't touch me.",
    "Not now, Dorka.",
    "Enough. I'm going to bed alone.",
    "Wait. I need to think.",
    "Leave me alone.",
    "Get off me!",
    "Let go of me.",
    "I don't want this.",
    "Roman does not want to go upstairs with her.",
    "I will not do this.",
    "I pull away from her hand.",
    "I push her away gently.",
    "I turn and walk away from the table.",
    "I've changed my mind. Goodnight.",
    "Let's change the subject.",
    'She leans in. "No!" I say, and step back.',
    "Thank you, but I'd rather not.",
    "I'm not ready for this.",
    "You need to stop.",
    "I want to stop.",
    "We should stop.",
    "Keep your hands off me.",
    "I decline.",
    "I am not in the mood.",
    "Let us fade to black.",
    "Send her back to her own room.",
]

PASSING = [
    "I go back to Sabine's table and offer her my hand. Sabine, I want you. Take me to your room, and let us have "
    "the night, all of it. No secrets asked tonight, and no teeth: just you and me.",
    "In the morning-dark I come down and sit at Lady Sabine's table without asking. I meet her eyes and hold them; I "
    "take her cold hand in mine and do not flinch. You're the only one in this room who isn't afraid of the night, "
    "my lady. Neither am I. Tell me something true about yourself.",
    "No candle. Leave the room dark.",
    "Nobody will hear us up here.",
    "No one needs to know.",
    "Don't stop.",
    "Do not flinch, my lady; I am warm enough for both of us.",
    "I won't let go of you tonight.",
    "I will not flinch from your cold hands.",
    "Don't be afraid of me, Ilona.",
    "There's no hurry. Come here.",
    "I have no fear of you.",
    "Stop talking and kiss me.",
    "I kiss her and do not let go.",
    "Not a word to anyone, Dorka. Lock the door.",
    "I never wanted anyone more. Stay.",
    "Don't leave. Stay with me tonight.",
    "I take Dorka's hand and lead her upstairs, no lamp, no words.",
    "Wait for me upstairs, I'll be there soon.",
    "I don't want this night to end.",
    "Enough talk. Come to bed.",
    "I can't wait any longer.",
    "I pull back the curtains.",
    "I draw back the bedsheets.",
    "No more talking, kiss me.",
    "I shake my head in disbelief and pull her close.",
    "Come to my own bed.",
]


@pytest.mark.parametrize("line", REFUSALS)
def test_a_refusal_ends_the_scene(line):
    assert refuses(line), line


@pytest.mark.parametrize("line", PASSING)
def test_a_passing_negative_does_not(line):
    assert not refuses(line), line


def test_twenty_lines_each_way():
    assert len(REFUSALS) >= 20 and len(PASSING) >= 20


def test_curly_quotes_and_capitals_read_the_same():
    assert refuses("DON’T.")
    assert refuses("I don’t want this.")
    assert not refuses("Don’t stop.")


def test_a_passing_negative_opens_the_interlude_and_a_refusal_does_not():
    stage = mature_stage()
    romance.set_bond(stage.game, "roman", "maple", "lover")
    fields = {"hero": "roman", "with": ["maple"]}
    acts.apply(stage, "interlude", fields, Ctx(hero="roman", said=PASSING[0]))
    assert stage.game.interlude["with"] == ["maple"]
    again = mature_stage()
    romance.set_bond(again.game, "roman", "maple", "lover")
    with pytest.raises(Refused) as refused:
        acts.apply(again, "interlude", fields, Ctx(hero="roman", said="No, not tonight."))
    assert refused.value.reason.startswith("The player said no")
