"""The real content of the Dappled Downs as a game in play, for the engine tests (stagehand, acts, turn).

Every person the act places stands where the act puts them, already met (no first greeting); Roman (seat 1) and Nina
(seat 2) stand where a test says (cell names). The content is loaded once: nothing in the tests changes it. The game
is at the level a new game starts at ("story", game/rules/difficulty.py), as the owner plays it.
"""

from functools import cache
from pathlib import Path

from game.content.load import load
from game.content.model import Content
from game.rules.difficulty import NEW_GAME
from game.rules.grid import parse_cell
from game.rules.sight import hex_of
from game.state.model import Game, Seat
from game.table.cast import figure_of_hero, figure_of_person
from game.table.stagehand import Stagehand

ROOT = Path(__file__).resolve().parents[2] / "content"
WELL_LANE = {"roman": "L23", "nina": "J23"}  # beside Nib (K23); Gorp is at M24


@cache
def real_content() -> Content:
    return load(ROOT)


def real_game(heroes: dict[str, str] | None = None, zone: str = "thimblewick", known: bool = True) -> Game:
    """`known`: the party has seen the whole zone before (a hero may walk anywhere; who stands in sight is still
    who the heroes see now). False: it knows only what it sees."""
    content = real_content()
    figures = {p.id: figure_of_person(p) for p in content.act.people.values()}
    seats = []
    for n, (hero, at) in enumerate((heroes or WELL_LANE).items(), start=1):
        figures[hero] = figure_of_hero(content.heroes[hero], n, zone, parse_cell(at), content)
        seats.append(Seat(id=n, hero=hero, owner="host" if n == 1 else f"p{n}"))
    figures["folio"].cell = parse_cell("K21")
    return Game(
        id="g-test",
        world="dappled-downs",
        act=content.act.id,
        zone=zone,
        phase="play",
        zones_open=["thimblewick", "underburrow"],
        seats=seats,
        figures=figures,
        quests={"pie-panic": "open"},
        known={zone: all_known(content.zones[zone])} if known else {},
        difficulty=NEW_GAME,
        greeted=list(content.act.people),  # in play: the people are met (first greetings: tests/table/test_greeting.py)
    )


def all_known(zone) -> str:
    """Every square of the zone, as Game.known keeps it."""
    return hex_of(((x, y) for y in range(zone.height) for x in range(zone.width)), zone.width, zone.height)


def real_stage(rng=None, heroes: dict[str, str] | None = None) -> Stagehand:
    return Stagehand(real_game(heroes), real_content(), rng)


def kinds_of(events: list[dict]) -> list[str]:
    """Each event as one word: its cue, else its kind (and what, for a state event)."""
    out = []
    for event in events:
        if event["kind"] == "cue":
            out.append(event["cue"])
        elif event["kind"] == "state" and event.get("what"):
            out.append(event["what"])
        else:
            out.append(event["kind"])
    return out


def ids_in(event: dict) -> list[str]:
    return [f["id"] for f in event["state"]["figures"]]
