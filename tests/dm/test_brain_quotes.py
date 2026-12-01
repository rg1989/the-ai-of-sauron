"""A reply whose text has unescaped double quotes inside a string (play-1: "Expecting ',' delimiter" cost a second
brain call of 5-11 s, and twice the whole answer) is mended, not thrown away."""

import pytest

from game.dm.brain import Unparsable, read_json_text


def answer_of(text: str) -> dict:
    return {"content": [{"type": "text", "text": text}]}


def test_inner_quotes_in_a_line_are_mended():
    raw = '{"steps": [{"say": {"by": "nib", "text": "He said "mine" loudly.", "mood": ""}}], "uses_action": false}'
    found = read_json_text(answer_of(raw))
    assert found["steps"][0]["say"]["text"] == 'He said "mine" loudly.'
    assert found["uses_action"] is False


def test_a_quoted_word_at_the_end_of_a_line_is_mended():
    raw = '{"steps": [{"say": {"by": "folio", "text": "Chapter Nine: "The Toll"", "mood": "proud"}}]}'
    assert read_json_text(answer_of(raw))["steps"][0]["say"]["text"] == 'Chapter Nine: "The Toll"'


def test_a_broken_object_that_quotes_cannot_mend_is_still_unparsable():
    with pytest.raises(Unparsable):
        read_json_text(answer_of('{"steps": [{"say": {"by" "nib"}}'))


def test_a_trailing_comma_is_mended():
    """fix-1 live: "Expecting property name enclosed in double quotes" cost a second call of 11 s."""
    raw = '{"steps": [{"say": {"by": "gorp", "text": "Pie!", "mood": "",}},], "uses_action": true,}'
    found = read_json_text(answer_of(raw))
    assert found["steps"][0]["say"]["text"] == "Pie!" and found["uses_action"] is True


def test_an_unparsable_reply_says_where_it_broke():
    with pytest.raises(Unparsable) as broken:
        read_json_text(answer_of('{"steps": [{"say": {"by" "nib"}}'))
    assert "near" in str(broken.value)


def test_comma_after_unescaped_inner_quote_is_mended():
    raw = (
        '{"steps": [{"say": {"by": "narrator", "text": "He said "no", then left", "mood": ""}}], '
        '"uses_action": false}'
    )
    found = read_json_text(answer_of(raw))
    assert found["steps"][0]["say"]["text"] == 'He said "no", then left'


def test_missing_comma_between_object_keys_does_not_eat_the_next_key():
    raw = '{"by": "narrator" "text": "hi"}'
    with pytest.raises(Unparsable):
        read_json_text(answer_of(raw))
