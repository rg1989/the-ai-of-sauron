"""The lobby of a mature act (docs/notes/mature.md, point 1): the owner's word of 2026-11-22, "assume we're all
adults", took the agreement box away: Begin begins. The story card of a mature act says so in plain words."""

import pytest

from game.content.mature import NOTICE
from game.table import campaigns
from game.table.errors import Refused
from game.table.identity import Player
from game.table.table import Table
from game.voice.engines import SilentEngine
from game.voice.speaker import Speaker
from tests.table.mature_act import mature_content
from tests.table.real_world import real_content
from tests.table.tables import HOST, Clock, Echo, close

GUEST = Player("guest-1", "")
STORY = "runaway-bestiary"


@pytest.fixture
def table(tmp_path):
    made = []

    def make(content=None):
        content = content or mature_content()
        saves = tmp_path / f"saves{len(made)}"
        speaker = Speaker(SilentEngine(), content.voices, saves)
        built = Table(content, Echo(), speaker, saves, clock=Clock(), game_ids=lambda: "g-test", ticker=False)
        built.subscribe(HOST)
        built.subscribe(GUEST)
        built.command(HOST, "new", {"campaign": STORY, "mode": "multiplayer"})
        built.command(HOST, "name", {"name": "Anna"})
        built.command(GUEST, "name", {"name": "Ben"})
        built.command(HOST, "claim", {"hero": "roman"})
        built.command(GUEST, "claim", {"hero": "nina"})
        made.append(built)
        return built

    yield make
    for built in made:
        close(built)


def refused(table, player, kind, **args) -> Refused:
    with pytest.raises(Refused) as caught:
        table.command(player, kind, args)
    return caught.value


def test_a_mature_act_begins_with_no_agreement(table):
    """Owner, 2026-11-22: "remove the whole block, assume we're all adults": no tick, no wait at Begin."""
    game = table()
    game.command(HOST, "begin", {})
    assert game.game.phase == "play"
    assert refused(game, HOST, "agree", yes=True).status == 404  # the command is gone


def test_a_late_player_takes_no_hero_in_play(table):
    game = table()
    game.command(HOST, "begin", {})
    late = Player("late-1", "")
    game.subscribe(late)
    assert refused(game, late, "claim", hero="krug-fernhollow").reason == "The story has begun: its heroes stay."


def test_a_mature_story_card_says_so():
    card = campaigns.listed({STORY: mature_content()})[0]
    assert card["rating"] == "mature" and card["notice"] == NOTICE


def test_a_plain_story_card_is_as_before():
    card = campaigns.listed({STORY: real_content()})[0]
    assert set(card) == {"id", "name", "tone", "overview", "cover"}
