"""A line's text is tidied before it is spoken (play-3 hand [21], slice [68]): a stray closing bracket goes, and a
line that breaks off on a dash ends at its last whole sentence."""

import pytest

from game.dm.tidy import tidy

CASES = [
    ("That was a relocation fee!)", "That was a relocation fee!"),
    (
        "The Missing Pages board on the square lists who is loose and where. Start there, do read the board —",
        "The Missing Pages board on the square lists who is loose and where.",
    ),
    ("Start there, do read the board —", "Start there, do read the board."),
    ("Mind the gap -", "Mind the gap."),
    ("A pie (a big one) rolls away.", "A pie (a big one) rolls away."),
    ("Wait — what?", "Wait — what?"),
    ("(He sighs.)", "(He sighs.)"),
    ("Hello (friend", "Hello friend"),
]


@pytest.mark.parametrize("text,tidied", CASES)
def test_a_line_is_tidied(text, tidied):
    assert tidy(text) == tidied


def test_a_parsed_say_is_tidied():
    from game.dm.reply import parse

    steps, problems = parse({"steps": [{"say": {"by": "nib", "text": "A fee!)"}}], "uses_action": False})
    assert not problems and steps[0].text == "A fee!"
