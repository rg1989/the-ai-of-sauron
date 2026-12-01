"""A beaten party wakes at the act's refuge (game/table/refuge.py): when a fight ends with every hero down, each
hero stands again with 1 HP, the party is carried to free squares at the refuge's place (a travel when it is another
zone), Game.defeats counts it, and the DM's aftermath tells the facts. No rematch is recorded. An act with no refuge
plays as today (tests/table/test_party_beaten.py)."""

from dataclasses import asdict

from game.dm.board_text import named_places
from game.rules.grid import distance
from game.state.model import Fight
from game.state.store import game_from
from game.table import creatures
from game.table.stagehand import Stagehand
from tests.rules.boards import Dice
from tests.table.act_rules import slay_content
from tests.table.real_world import real_game

CRYPT = {"zone": "underburrow", "place": "The Crystal Grotto", "line": "Someone dragged you here before dawn."}
INN = {"zone": "thimblewick", "place": "The Inkwell Tower", "line": "You wake by a cold hearth."}


class Work:
    def __init__(self, game, content):
        self.content = content
        self.stage = Stagehand(game, content, Dice(10))

    @property
    def game(self):
        return self.stage.game

    def publish(self):
        pass

    def clear_end_pending(self):
        pass


def beaten(refuge):
    game = real_game()
    game.fight = Fight(order=["roman", "nib", "nina", "gorp"], move_left=6)
    for hero in ("roman", "nina"):
        game.figures[hero].hp, game.figures[hero].down = 0, True
    return Work(game, slay_content(refuge=refuge))


def place_cell(work, refuge):
    zone = work.content.zones[refuge["zone"]]
    return next(cell for name, cell in named_places(zone) if name == refuge["place"])


def test_a_beaten_party_wakes_at_the_refuge_in_another_zone_with_1_hp():
    work = beaten(CRYPT)
    ask, _ = creatures.close_fight(work)
    game = work.game
    assert game.zone == "underburrow" and game.fight is None
    at = place_cell(work, CRYPT)
    for hero in ("roman", "nina", "folio"):
        fig = game.figures[hero]
        assert fig.zone == "underburrow" and distance(fig.cell, at) <= 4, hero
    assert [game.figures[h].hp for h in ("roman", "nina")] == [1, 1]
    assert game.defeats == 1 and game.bested_by == []
    assert {game.figures[k].zone for k in ("nib", "gorp")} == {"thimblewick"}  # nobody ran off: the party left


def test_the_beaten_party_rises_then_travels_to_the_refuge():
    work = beaten(CRYPT)
    creatures.close_fight(work)
    cues = [e for e in work.stage.take() if e["kind"] == "cue"]
    assert [e["cue"] for e in cues] == ["rise", "rise", "travel"]
    assert {e["who"]: e["amount"] for e in cues[:2]} == {"roman": 1, "nina": 1}
    travel = cues[-1]
    assert set(travel["who"]) == {"roman", "nina", "folio"} and travel["to"] == "underburrow"
    assert travel["state"]["zone"] == "underburrow"


def test_the_aftermath_tells_the_defeat_where_they_wake_the_line_and_the_count():
    work = beaten(CRYPT)
    ask, _ = creatures.close_fight(work)
    assert "Every hero went down: the party was beaten." in ask
    assert "The Crystal Grotto" in ask and "The Underburrow" in ask and "1 hit point" in ask
    assert CRYPT["line"] in ask and "first time" in ask
    assert "half their health" not in ask and "knocked silly" not in ask
    work.game.fight = Fight(order=["roman", "nina", "snikk"], move_left=6)
    for hero in ("roman", "nina"):
        work.game.figures[hero].hp, work.game.figures[hero].down = 0, True
    again, _ = creatures.close_fight(work)
    assert work.game.defeats == 2 and "2 times now" in again


def test_a_refuge_in_the_fight_s_own_zone_moves_the_party_and_the_foes_run_off():
    work = beaten(INN)
    creatures.close_fight(work)
    game = work.game
    at = place_cell(work, INN)
    assert game.zone == "thimblewick"
    assert all(distance(game.figures[h].cell, at) <= 4 for h in ("roman", "nina"))
    assert game.figures["nib"].zone == "underburrow"  # the thieves ran off with their pies, as today
    assert game.defeats == 1


def test_the_count_of_defeats_is_saved_and_an_old_save_has_none():
    game = real_game()
    game.defeats = 3
    assert game_from(asdict(game)).defeats == 3
    data = asdict(real_game())
    del data["defeats"]
    assert game_from(data).defeats == 0


def test_without_a_refuge_a_beaten_party_lies_there_as_today():
    work = beaten(None)
    creatures.close_fight(work)
    assert work.game.zone == "thimblewick" and work.game.defeats == 0
    assert [work.game.figures[h].hp for h in ("roman", "nina")] == [4, 5]


def test_the_act_s_line_is_told_word_for_word_after_the_travel():
    """The final play (run `beaten`): the act's "one more night has gone the lord's way" was in the DM's ask among the
    facts, and the DM's own two lines left it out. The narrator now says it as written."""
    work = beaten(CRYPT)
    ask, plain = creatures.close_fight(work)
    events = work.stage.take()
    kinds = [e.get("cue") or e["kind"] for e in events if e["kind"] in ("cue", "line")]
    assert kinds[-2:] == ["travel", "line"]
    line = events[-1] if events[-1]["kind"] == "line" else next(e for e in events if e["kind"] == "line")
    assert (line["by"], line["text"]) == ("narrator", CRYPT["line"])
    assert "never say it again" in ask


def test_a_refuge_with_no_line_tells_none():
    work = beaten({**CRYPT, "line": ""})
    creatures.close_fight(work)
    assert not [e for e in work.stage.take() if e["kind"] == "line"]
