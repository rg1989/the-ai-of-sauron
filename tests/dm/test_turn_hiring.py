"""Hiring a guide (acceptance 1: a newcomer exists only through spawn and, once hired, goes down the well with the
party). Play-3 break_it: "Is there anyone around who could guide us down the old well?" and "You there! Will you
join us as our guide, for a pie?" were answered "none in sight" three times, with no spawn. A player who asks for a
guide, a helper or someone to hire gets one: when the reply spawns nobody, the repair round is told the spawn step;
when a newcomer stands here and the player hires them, it is told the join_party step."""

import copy

import pytest

from game.dm.fake import FakeBrain
from game.dm.hiring import missed_hire
from game.dm.turn import answer
from tests.dm.test_turn import ROMAN_FIRST, do, reply, say
from tests.rules.boards import Dice
from tests.table.real_world import kinds_of, real_content, real_stage

ASK = "Is there anyone around who could guide us down the old well?"
HIRE = "You there! Will you join us as our guide, for a pie?"
NOBODY = say("narrator", "Folio rustles: none in sight but the rope.")


def peep(stage) -> str:
    fid = stage.spawn("kobold", "Peep", "roman", "neutral")
    stage.take()
    return fid


def test_a_guide_asked_for_and_not_spawned_is_spawned_in_the_repair():
    stage = real_stage()
    spawn = do("spawn", kind="kobold", name="Skitter", near="roman", side="neutral")
    brain = FakeBrain(reply(NOBODY), reply(spawn, say("narrator", "A kobold pops out of a crate.")))
    out = answer(stage, real_content(), brain, "roman", ASK)
    asked = brain.calls[1][1]
    assert "asks for someone" in asked and '"act": "spawn"' in asked and '"kind": "kobold"' in asked
    assert '"near": "roman"' in asked
    assert "spawn" in kinds_of(out.events)


def test_a_newcomer_hired_and_not_joined_joins_in_the_repair():
    stage = real_stage()
    fid = peep(stage)
    joins = do("join_party", who=fid)
    brain = FakeBrain(reply(say(fid, "A pie? Deal!")), reply(say(fid, "A pie? Deal!"), joins))
    out = answer(stage, real_content(), brain, "nina", HIRE)
    assert f'"who": "{fid}"' in brain.calls[1][1] and "join_party" in brain.calls[1][1]
    assert "join_party" in kinds_of(out.events)
    assert stage.game.figures[fid].follows == "party"


def test_a_reply_that_spawns_the_guide_needs_no_repair():
    stage = real_stage()
    spawn = do("spawn", kind="kobold", name="Skitter", near="roman", side="neutral")
    brain = FakeBrain(reply(spawn, say("narrator", "A kobold pops out of a crate.")))
    answer(stage, real_content(), brain, "roman", ASK)
    assert len(brain.calls) == 1


def test_plain_talk_and_a_fight_ask_for_no_guide():
    stage = real_stage()
    brain = FakeBrain(reply(NOBODY))
    answer(stage, real_content(), brain, "roman", "What a lovely morning for pies.")
    assert len(brain.calls) == 1
    fight = real_stage(Dice(*ROMAN_FIRST))
    fight.start_fight(["nib", "gorp"], opener="roman")
    fight.take()
    brain = FakeBrain(reply(NOBODY))
    answer(fight, real_content(), brain, "roman", ASK)
    assert len(brain.calls) == 1


def test_a_guide_already_following_asks_for_nothing_more():
    stage = real_stage()
    fid = peep(stage)
    stage.join_party(fid)
    stage.take()
    brain = FakeBrain(reply(say(fid, "Down we go!")))
    answer(stage, real_content(), brain, "roman", "Guide us down the well, Peep!")
    assert len(brain.calls) == 1


# join review (hire_probe.py): the guide rule fired on any use of the word and on words to a placed person or the
# companion, and always spawned the first spawnable kind. Words to someone of the act, or "guide" that asks for
# nobody, need no newcomer.
@pytest.mark.parametrize(
    "said",
    [
        "Professor Quillfeather, will you guide us to the well?",
        "Folio, guide us to the well please.",
        "Nib, will you join us and lead us down?",
        "I follow the guide rope down the well.",
        "The guide book says the well is old.",
    ],
)
def test_words_to_someone_here_or_a_guide_rope_ask_for_no_newcomer(said):
    stage = real_stage()
    assert missed_hire(stage.game, stage.game, real_content(), "roman", said) is None


@pytest.mark.parametrize(
    "said",
    [
        ASK,
        HIRE,
        "We need a guide.",
        "Can anybody show us the way down?",
        "I want to hire someone to carry the pies.",
        "Nina and I need a guide for the well.",
    ],
)
def test_a_request_for_someone_new_asks_for_the_spawn(said):
    stage = real_stage()
    problem = missed_hire(stage.game, stage.game, real_content(), "roman", said)
    assert problem and '"act": "spawn"' in problem


def test_the_newcomer_is_of_a_kind_the_place_already_has():
    content = copy.deepcopy(real_content())
    content.kinds["mimic"]["spawnable"] = True  # sorts before kobold; nobody of the act is a mimic
    stage = real_stage()
    problem = missed_hire(stage.game, stage.game, content, "roman", ASK)
    assert '"kind": "kobold"' in problem


# join review, the Kokoro bot run (voice/server.log 04:38:55-04:39:08): "You there! Will you join us as our guide,
# for a pie?" to a waiting Peep; the reply bundled a pie handed "from ground g3" with the join, the repair sent the
# same give, the cut left no line, and the whole hire was "The DM lost the thread". When the cut would drop the
# whole answer of a player's words, the brain is asked once more to leave out what cannot be done.
def test_a_hire_bundled_with_a_give_that_cannot_be_done_still_joins_on_a_last_call():
    stage = real_stage()
    fid = peep(stage)
    bundled = reply(
        say(fid, "A pie? Deal!"),
        do("give", item="g3", **{"from": "ground g3"}, to=fid),
        do("join_party", who=fid),
    )
    plain = reply(say(fid, "A pie later? Deal!"), do("join_party", who=fid))
    brain = FakeBrain(bundled, bundled, plain)
    out = answer(stage, real_content(), brain, "nina", HIRE)
    assert not out.failed and out.calls == 3
    assert "leave" in brain.calls[2][1].lower() and "ground g3" in brain.calls[2][1]
    assert "join_party" in kinds_of(out.events) and stage.game.figures[fid].follows == "party"


def test_mute_spawnable_kinds_are_never_suggested_as_guides():
    content = copy.deepcopy(real_content())
    content.kinds["kobold"]["voice_of"] = "none"
    stage = real_stage()
    assert missed_hire(stage.game, stage.game, content, "roman", ASK) is None


def test_a_dm_check_is_not_overridden_by_missed_hire():
    stage = real_stage(Dice(15))
    brain = FakeBrain(
        reply(do("check", who="roman", skill="investigation", dc=12, why="look for a local guide")),
        reply(say("narrator", "Roman spots no one willing to go down the well.")),
    )
    out = answer(stage, real_content(), brain, "roman", ASK)
    assert out.calls == 2
    assert "RESULT:" in brain.calls[1][1]
    assert "asks for someone" not in brain.calls[1][1]


@pytest.mark.parametrize(
    "said",
    [
        "We do not need a guide.",
        "I refuse to hire him.",
        "Don't hire anyone for this.",
        "I won't ask anyone to guide us.",
    ],
)
def test_negated_guide_or_hire_words_never_trigger_missed_hire(said):
    stage = real_stage()
    assert missed_hire(stage.game, stage.game, real_content(), "roman", said) is None


def test_lowercase_act_person_name_does_not_spawn_a_newcomer():
    stage = real_stage()
    assert missed_hire(stage.game, stage.game, real_content(), "roman", "can folio help us guide the way?") is None
    assert missed_hire(stage.game, stage.game, real_content(), "roman", "can maple guide us to the well?") is None
