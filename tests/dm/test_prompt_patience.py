"""What the DM is told of its patience (docs/notes/patience-design.md section 4): a PATIENCE part in the turn prompt,
only for the hero whose player spoke and only when there is something to tell; each mood reads differently; a mishap
is told as a fact already done, to be told as an accident of the story with only what the BOARD shows. At calm the
turn prompt is byte for byte what it was, in both campaigns."""

from dataclasses import replace

from game.dm import prompt_patience
from game.dm.prompt import turn_prompt
from tests.table.real_world import ROOT, real_stage
from tests.table.test_kind_worlds_play import stage_of

SAID = ("roman", "I lick the well and declare myself king of soup")


def judged(stage, points: int, score: int, mishap=None, hero="roman"):
    stage.game.patience[hero] = points
    stage.game.judged = {"hero": hero, "score": score, "mishap": mishap}
    return stage


def part(stage, hero="roman") -> str:
    return prompt_patience.turn_part(stage.game, stage.content, hero)


def test_nothing_is_told_at_calm_or_with_no_judged_line():
    stage = real_stage()
    assert part(stage) == ""
    assert part(judged(stage, 0, 0)) == ""


def test_the_part_is_only_for_the_hero_whose_player_spoke():
    stage = judged(real_stage(), 4, 2)
    assert part(stage, "nina") == ""
    assert part(stage, None) == ""
    assert part(stage).startswith("PATIENCE with Roman's player")


def test_each_mood_reads_differently_from_the_one_before():
    texts = [part(judged(plain_stage(), points, 1)) for points in (1, 3, 6, 9)]
    assert len(set(texts)) == 4
    for mood, text in zip(("amused", "irritated", "angry", "fed_up"), texts, strict=True):
        assert prompt_patience.RULES[mood] in text
    assert "laugh" in texts[0].lower()
    assert "dry and short" in texts[1]
    assert "warn" in texts[2] and "never as the game or the table" in texts[2]  # play 2: "a word from the table"


def test_a_line_that_plays_the_story_is_answered_fairly_while_the_mood_eases():
    text = part(judged(real_stage(), 4, 0))
    assert prompt_patience.VERDICTS[0] in text
    assert prompt_patience.EASING in text
    assert prompt_patience.RULES["irritated"] not in text


def plain_stage():
    """The real Thimblewick in an act that gives no words of its own: the engine's."""
    stage = real_stage()
    stage.content = replace(stage.content, act=replace(stage.content.act, patience=None))
    return stage


def test_a_mishap_is_told_as_a_fact_done_with_only_what_the_board_shows():
    for kind in ("cold", "jinx", "hurt"):
        text = part(judged(plain_stage(), 8, 3, kind))
        assert "MISHAP" in text and prompt_patience.FACTS[kind].format(hero="Roman") in text
        assert (
            prompt_patience.TELLS[kind] in text and prompt_patience.BOARD in text and "BOARD" in prompt_patience.BOARD
        )
        assert (prompt_patience.DEFAULT_MISHAPS in text) == (kind != "cold")  # a cooling is told in the people


def test_only_a_hurt_is_told_as_an_injury():
    assert "nobody is hurt" in prompt_patience.TELLS["cold"] and "nobody is hurt" in prompt_patience.TELLS["jinx"]
    assert "hurts a little" in prompt_patience.TELLS["hurt"]


def test_the_acts_own_words_are_told_with_the_engines():
    stage = plain_stage()
    words = {"irritated": "a tired teacher's sigh", "mishaps": ["a pie in the face", "a slipped clog"]}
    stage.content = replace(stage.content, act=replace(stage.content.act, patience=words))
    text = part(judged(stage, 4, 2))
    assert "a tired teacher's sigh" in text and prompt_patience.RULES["irritated"] in text
    mishap = part(judged(stage, 8, 3, "jinx"))
    assert "a pie in the face; a slipped clog" in mishap and prompt_patience.DEFAULT_MISHAPS not in mishap


def test_the_turn_prompt_stays_the_same_bytes_at_calm_in_both_campaigns():
    stages = [
        (real_stage(), "roman", "nina"),
        (
            stage_of(ROOT, "the-invitation", "karnholt", {"krug-fernhollow": "AI13", "nina": "AI12"}),
            "krug-fernhollow",
            "nina",
        ),
    ]
    for stage, me, other in stages:
        said = (me, "I ask who keeps the keys here")
        before = turn_prompt(stage.game, stage.content, said)
        judged(stage, 0, 0, hero=me)
        stage.game.patience[other] = 7  # another player's mood is never told on this player's line
        assert turn_prompt(stage.game, stage.content, said) == before
        judged(stage, 3, 1, hero=me)
        assert turn_prompt(stage.game, stage.content, said) != before


def test_the_part_stands_after_the_players_words():
    stage = judged(real_stage(), 4, 2)
    text = turn_prompt(stage.game, stage.content, SAID)
    assert text.index("NOW: Roman") < text.index("PATIENCE with Roman's player")


def test_both_campaigns_give_the_teller_its_own_voice_at_each_mood():
    invitation = stage_of(ROOT, "the-invitation", "karnholt", {"krug-fernhollow": "AI13", "nina": "AI12"})
    for stage, hero in ((real_stage(), "roman"), (invitation, "krug-fernhollow")):
        for points, mood in ((1, "amused"), (3, "irritated"), (6, "angry")):
            assert stage.content.act.patience[mood] in part(judged(stage, points, 2, hero=hero), hero)
        mishap = part(judged(stage, 8, 3, "hurt", hero=hero), hero)
        assert stage.content.act.patience["fed_up"] in mishap and stage.content.act.patience["mishaps"][0] in mishap


REFUSALS = ("no result", "nothing the silly words want happens", "as if they had said something sensible")


def test_a_silly_act_happens_and_backfires_at_every_mood_never_a_flat_no():
    """Owner, 2026-11-22: the DM answered a silly act with "no, it does not happen". A hero may do what the player
    says; a silly or stupid act happens, and then goes wrong for them."""
    for points in (1, 3, 6, 9):
        text = part(judged(plain_stage(), points, 2))
        assert prompt_patience.LET_IT_HAPPEN in text
        assert not any(no in text.lower() for no in REFUSALS)
    with_mishap = part(judged(plain_stage(), 9, 3, mishap="hurt"))
    assert prompt_patience.LET_IT_HAPPEN in with_mishap
