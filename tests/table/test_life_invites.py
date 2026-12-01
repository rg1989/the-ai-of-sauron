"""The other one has a say (docs/decisions.md section 2a): a picked chat is an invite. A second clef-flash ask lets
the partner join, brush the starter off or walk away; a partner already gone leaves the starter snubbed. A figure
with no fitting line plays only an emote, never an empty bubble."""

import dataclasses

from game.decide.fake import FakeDecider
from game.rules.grid import distance, parse_cell
from game.table import life_invites
from tests.table.life_tables import WELL_LANE_NORTH, choice, cues, life_table
from tests.table.real_world import real_content
from tests.table.tables import close

PEOPLE = real_content().act.people
NIB_CHATS = "a5"  # nib: two written activities, look around, shuffle, snigger, then his first fresh exchange
GORP_OWN = "a0"  # gorp: "agree with Nib, a second too late" (emote yes)


def first_round(reply=None):
    """The scripted answers: Nib invites Gorp, Gorp's own pick; then Gorp's reply (None: the ask fails)."""
    answers = [{"nib": choice(NIB_CHATS), "gorp": choice(GORP_OWN)}]
    if reply is not None:
        answers.append({"gorp.reply": choice(reply)})
    return FakeDecider(*answers)


def invite_line() -> str:
    return PEOPLE["nib"].chats[0]["lines"][0]


def test_the_partner_is_asked_with_clef_flash_and_join_plays_the_exchange(tmp_path):
    fake = first_round("join")
    table, screens = life_table(tmp_path, fake, WELL_LANE_NORTH)
    try:
        assert table.life.round()
        model, state, questions = fake.calls[1]
        assert model == "clef-flash" and list(questions) == ["gorp.reply"]
        asked = questions["gorp.reply"]
        assert set(asked["criteria"]) == {"join", "brush", "away"}
        assert invite_line() in asked["instructions"] and "Gorp" in state
        (chat,) = cues(screens, "chat")
        assert chat["lines"] == list(PEOPLE["nib"].chats[0]["lines"]) and chat["with"] == "gorp"
        assert not [e for e in cues(screens, "emote") if e["who"] == "gorp"]  # his own pick is dropped
    finally:
        close(table)


def test_no_reply_is_a_join(tmp_path):
    fake = first_round(None)
    table, screens = life_table(tmp_path, fake, WELL_LANE_NORTH)
    try:
        assert table.life.round()
        assert len(fake.calls) == 2
        (chat,) = cues(screens, "chat")
        assert chat["lines"] == list(PEOPLE["nib"].chats[0]["lines"])
    finally:
        close(table)


def test_no_invite_means_no_second_ask(tmp_path):
    fake = FakeDecider({"nib": choice("a2"), "gorp": choice(GORP_OWN)})
    table, _ = life_table(tmp_path, fake, WELL_LANE_NORTH)
    try:
        assert table.life.round()
        assert len(fake.calls) == 1
    finally:
        close(table)


def test_a_brush_off_is_the_partners_line_then_the_starters_snub_and_the_partner_goes_on(tmp_path):
    fake = first_round("brush")
    table, screens = life_table(tmp_path, fake, WELL_LANE_NORTH)
    try:
        assert table.life.round()
        (chat,) = cues(screens, "chat")
        assert chat["who"] == "nib" and chat["with"] == "gorp" and chat["by"] == ["nib", "gorp", "nib"]
        first, brushed, snubbed = chat["lines"]
        assert first == invite_line()
        assert brushed in PEOPLE["gorp"].brushoffs and snubbed in PEOPLE["nib"].snubbed
        assert chat["emote"] in life_invites.SNUB_EMOTES
        assert [e["emote"] for e in cues(screens, "emote") if e["who"] == "gorp"] == ["yes"]  # his own pick
    finally:
        close(table)


def test_walk_away_walks_the_partner_out_of_range_and_the_starter_is_snubbed(tmp_path):
    fake = first_round("away")
    table, screens = life_table(tmp_path, fake, WELL_LANE_NORTH)
    try:
        assert table.life.round()
        nib, gorp = table.game.figures["nib"], table.game.figures["gorp"]
        assert distance(nib.cell, gorp.cell) > 3
        assert distance(gorp.cell, PEOPLE["gorp"].cell) <= 2  # a foe keeps beside its post
        assert any(w.get("who") == "gorp" for w in cues(screens, "walk"))
        (chat,) = cues(screens, "chat")
        assert "with" not in chat and chat["by"] == ["nib", "nib"]
        assert chat["lines"][0] == invite_line() and chat["lines"][1] in PEOPLE["nib"].snubbed
    finally:
        close(table)


def test_a_partner_gone_before_the_chat_plays_leaves_the_starter_snubbed(tmp_path):
    table, screens = life_table(tmp_path, FakeDecider(), WELL_LANE_NORTH)
    try:
        with table.lock:
            plan = table.life.prepare()
        rolled = table.life.pick(plan, {"nib": choice(NIB_CHATS), "gorp": choice(GORP_OWN)})
        with table.lock:
            table.game.figures["gorp"].cell = parse_cell("Q27")  # gone off while the reply was asked
        assert table.life.stage(plan, rolled, {"gorp.reply": choice("join")})
        (chat,) = cues(screens, "chat")
        assert "with" not in chat and chat["by"] == ["nib"] and chat["lines"][0] in PEOPLE["nib"].snubbed
    finally:
        close(table)


def without_lines(table, *who):
    people = dict(table.content.act.people)
    for fid in who:
        people[fid] = dataclasses.replace(people[fid], brushoffs=(), snubbed=())
    act = dataclasses.replace(table.content.act, people=people)
    table.content = dataclasses.replace(table.content, act=act)


def test_with_no_fitting_line_only_an_emote_plays(tmp_path):
    table, screens = life_table(tmp_path, FakeDecider(), WELL_LANE_NORTH)
    try:
        without_lines(table, "nib")
        with table.lock:
            plan = table.life.prepare()
        rolled = table.life.pick(plan, {"nib": choice(NIB_CHATS), "gorp": choice(GORP_OWN)})
        with table.lock:
            table.game.figures["gorp"].status = "gone"
        assert table.life.stage(plan, rolled, None)
        assert cues(screens, "chat") == []  # no empty bubble
        assert [e["emote"] for e in cues(screens, "emote") if e["who"] == "nib"][0] in life_invites.SNUB_EMOTES
    finally:
        close(table)


def test_a_brush_off_with_no_lines_is_the_invite_and_two_emotes(tmp_path):
    fake = first_round("brush")
    table, screens = life_table(tmp_path, fake, WELL_LANE_NORTH)
    try:
        without_lines(table, "nib", "gorp")
        assert table.life.round()
        (chat,) = cues(screens, "chat")
        assert chat["lines"] == [invite_line()] and chat["by"] == ["nib"]
        assert chat["emote"] in life_invites.SNUB_EMOTES
        gorp = [e["emote"] for e in cues(screens, "emote") if e["who"] == "gorp"]
        assert life_invites.BRUSH_EMOTE in gorp
    finally:
        close(table)
