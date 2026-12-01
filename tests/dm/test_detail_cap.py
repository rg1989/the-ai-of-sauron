"""The Detail slider kept by code (game/dm/detail_cap.py; on live GLM "Terse" was still told at normal length): at
Terse a reply keeps two say steps of one sentence each, at Short three of two; do steps stay; an open interlude and
the other steps are never cut."""

from game.dm.detail_cap import trimmed
from tests.table.real_world import real_content, real_game


def say(by, text):
    return {"say": {"by": by, "text": text, "mood": "calm"}}


WALK = {"do": {"act": "walk", "who": "maple", "to": "the well"}}
RAW = {
    "steps": [
        say("narrator", "The fire pops. Snow ticks at the shutters. A dog barks far off."),
        WALK,
        say("maple", "My pies! Gone! Who would do this? I baked all night."),
        say("mayor", "Calm yourself, Maple. We will find them."),
        say("narrator", "Everyone looks at you."),
    ],
    "uses_action": False,
}


def at(level):
    game = real_game()
    game.style["detail"] = level
    return game


def texts(raw):
    return [s["say"]["text"] for s in raw["steps"] if "say" in s]


def test_terse_keeps_two_lines_of_one_sentence_and_every_act():
    out = trimmed(RAW, at(0), real_content())
    assert texts(out) == ["The fire pops.", "My pies!"]
    assert WALK in out["steps"] and out["uses_action"] is False
    assert len(texts(RAW)) == 4  # the brain's reply itself is left as it was


def test_short_keeps_three_lines_of_two_sentences():
    out = trimmed(RAW, at(1), real_content())
    assert texts(out) == [
        "The fire pops. Snow ticks at the shutters.",
        "My pies! Gone!",
        "Calm yourself, Maple. We will find them.",
    ]


def test_normal_and_up_or_an_open_interlude_are_never_cut():
    assert trimmed(RAW, at(2), real_content()) is RAW
    game = at(0)
    game.interlude = {"hero": "roman", "with": ["maple"], "card": "x"}
    assert trimmed(RAW, game, real_content()) is RAW
    assert trimmed("not a reply", at(0), real_content()) == "not a reply"
