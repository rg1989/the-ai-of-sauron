"""The campaigns the story selector lists (docs/SPEC.md section 5b): the acts of the content that can be played, each
with its name, tone, overview and a cover painting that exists, served under /art/. The content check refuses a
cover that names a missing file."""

from dataclasses import replace
from pathlib import Path

import pytest

from game.config import Config
from game.content.check_cards import cover_files
from game.server import files
from game.table import campaigns
from game.table.errors import Refused
from tests.table.real_world import real_content

REPO = Path(__file__).resolve().parents[2]


def bestiary() -> dict:
    """The table's campaigns when it is given the one content of the Runaway Bestiary."""
    return campaigns.library(real_content())


def test_a_content_alone_is_a_library_of_its_one_campaign():
    assert list(bestiary()) == ["runaway-bestiary"] and bestiary()["runaway-bestiary"] is real_content()
    assert campaigns.library(bestiary()) == bestiary()


def test_the_one_campaign_today_is_the_runaway_bestiary_with_its_card():
    listed = campaigns.listed(bestiary())
    assert [c["id"] for c in listed] == ["runaway-bestiary"]
    card = listed[0]
    assert set(card) == {"id", "name", "tone", "overview", "cover"}
    assert card["name"] == "The Runaway Bestiary"
    assert card["tone"].startswith("Bright storybook comedy") and card["overview"].startswith("In the Dappled Downs")


def test_the_cover_is_a_painting_that_exists_and_is_served_under_art():
    cover = campaigns.listed(bestiary())[0]["cover"]
    assert cover.startswith("/art/") and cover.endswith(".jpg")
    assert (REPO / cover.lstrip("/")).is_file()
    hit = files.resolve(Config.from_env({}, root=str(REPO)), cover)
    assert hit is not None and hit[1] == "image/jpeg"


def test_a_known_campaign_is_found_and_an_unknown_one_is_refused_with_the_names():
    assert campaigns.chosen(bestiary(), "runaway-bestiary") == "runaway-bestiary"
    with pytest.raises(Refused) as refused:
        campaigns.chosen(bestiary(), "lost-mines")
    assert refused.value.status == 400 and "The Runaway Bestiary" in refused.value.reason


def test_the_campaign_of_a_game_is_its_act_or_none_in_the_menu():
    content = bestiary()
    assert campaigns.of("runaway-bestiary", content) == {"id": "runaway-bestiary", "name": "The Runaway Bestiary"}
    assert campaigns.of("", content) is None


def test_the_content_check_refuses_a_cover_that_is_missing(tmp_path):
    content = real_content()
    gone = replace(content, act=replace(content.act, cover="art/cutscenes/runaway-bestiary/nowhere.jpg"))
    assert cover_files(gone, REPO) == [
        "act runaway-bestiary: cover art/cutscenes/runaway-bestiary/nowhere.jpg is missing"
    ]
    assert cover_files(content, REPO) == []
