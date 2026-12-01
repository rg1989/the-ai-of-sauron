"""A table that holds many campaigns (docs/SPEC.md section 5b): the story selector lists every act of every world,
the host's choice sets the content the game plays with, a saved game goes on with its own campaign's content, and a
save of a campaign the content no longer has is refused. The second campaign is a world made by `new world` in
tmp_path from a copy of the real content: no code names it."""

import io
import json
import logging
import random
import shutil
from pathlib import Path

import pytest

from game.config import REPO
from game.content.__main__ import main as content_main
from game.content.library import load_all
from game.table.errors import Refused
from game.table.table import Table
from game.voice.engines import SilentEngine
from game.voice.speaker import Speaker
from tests.table.tables import HOST, Clock, Echo, close

STORY = "runaway-bestiary"
SECOND = "night-vigil"
TEXTS = {"overview": "A vigil in the vale.", "tone": "Quiet dread.", "prologue": "Night.", "opening": "The bell."}


@pytest.fixture(scope="module")
def contents(tmp_path_factory) -> dict:
    """The real campaign and a second one, made with the content tools and filled in."""
    root = tmp_path_factory.mktemp("many") / "content"
    shutil.copytree(Path(REPO) / "content", root)
    for world in (root / "worlds").iterdir():  # only the first world: the test names every campaign it expects
        if world.name != "dappled-downs":
            shutil.rmtree(world)
    argv = ["--content", str(root), "--art", REPO, "new", "world", "test-vale", "--act", SECOND]
    assert content_main(argv, io.StringIO()) == 0
    act_path = root / "worlds" / "test-vale" / "acts" / f"{SECOND}.json"
    act = json.loads(act_path.read_text())
    act.update(TEXTS, ready_heroes=["roman", "nina"])
    act_path.write_text(json.dumps(act))
    loaded, problems = load_all(root)
    assert problems == []
    return loaded


def table_of(contents: dict, saves: Path) -> Table:
    first = next(iter(contents.values()))
    speaker = Speaker(SilentEngine(), first.voices, saves)
    return Table(
        contents, Echo(), speaker, saves, clock=Clock(), rng=random.Random(3), game_ids=lambda: "g-test", ticker=False
    )


def begun(table: Table, campaign: str) -> None:
    table.subscribe(HOST)
    table.command(HOST, "new", {"campaign": campaign, "mode": "solo"})
    table.command(HOST, "claim", {"hero": "roman"})
    table.command(HOST, "begin", {})
    assert table.idle(10)


def test_the_menu_lists_every_campaign(contents, tmp_path):
    table = table_of(contents, tmp_path / "saves")
    try:
        state = table.state(HOST)
        assert state["phase"] == "menu" and state["campaign"] is None
        assert [c["id"] for c in state["campaigns"]] == [STORY, SECOND]
        assert state["campaigns"][1]["name"] == "Night Vigil" and state["campaigns"][1]["cover"] is None
    finally:
        close(table)


def test_choosing_the_second_campaign_plays_with_its_content(contents, tmp_path):
    table = table_of(contents, tmp_path / "saves")
    try:
        begun(table, SECOND)
        assert table.content is contents[SECOND]
        state = table.state(HOST)
        assert state["phase"] == "play" and state["campaign"] == {"id": SECOND, "name": "Night Vigil"}
        assert state["world"] == "test-vale" and state["zone"] == "test-vale-start"
        assert table.game.figures["roman"].zone == "test-vale-start"
    finally:
        close(table)


def test_a_new_game_of_the_first_campaign_plays_the_bestiary_again(contents, tmp_path):
    table = table_of(contents, tmp_path / "saves")
    try:
        begun(table, SECOND)
        table.command(HOST, "new", {"campaign": STORY, "mode": "solo"})
        assert table.content is contents[STORY]
        assert table.game.act == STORY and table.game.zone == "thimblewick" and "nib" in table.game.figures
    finally:
        close(table)


def test_a_saved_game_goes_on_with_its_own_campaign(contents, tmp_path):
    first = table_of(contents, tmp_path / "saves")
    begun(first, SECOND)
    close(first)
    again = table_of(contents, tmp_path / "saves")
    try:
        assert again.game.phase == "play" and again.game.act == SECOND
        assert again.content is contents[SECOND]
    finally:
        close(again)


def test_a_save_of_a_campaign_the_content_no_longer_has_is_refused(contents, tmp_path, caplog):
    first = table_of(contents, tmp_path / "saves")
    begun(first, SECOND)
    close(first)
    with caplog.at_level(logging.ERROR, logger="game.table.saved"):
        again = table_of({STORY: contents[STORY]}, tmp_path / "saves")
    try:
        assert again.game.phase == "menu" and again.content is contents[STORY]
        assert len(list((tmp_path / "saves").glob("current.unknown-*.json"))) == 1
        assert "The saved game plays the story night-vigil, which this content does not have" in caplog.text
    finally:
        close(again)


def test_an_unknown_campaign_is_refused_with_every_name(contents, tmp_path):
    table = table_of(contents, tmp_path / "saves")
    try:
        table.subscribe(HOST)
        with pytest.raises(Refused) as refused:
            table.command(HOST, "new", {"campaign": "lost-mines", "mode": "solo"})
        assert refused.value.reason == "There is no such story. Choose The Runaway Bestiary or Night Vigil."
        assert table.game.phase == "menu"
    finally:
        close(table)
