"""The pie fight set up as the game sets it up (tools/odds.py): the real content, two heroes on their seats and
every person of the act where the act puts them, then the way the fight opens.

    content_of(root=None) -> Content           the real content (loaded once)
    prepare(content, heroes, opening, level="story") -> Ready
                                               the board just before the fight, walked once (no dice in it), at
                                               that difficulty (game/rules/difficulty.py; a new game's by default)
    begin(content, ready, rng) -> Game         a copy of that board with the fight started (initiative rolled)

Openings:
    saw      the walks of the slice bot (tools/playthrough/slice_bot.py): hero 1 to the tower door and out, hero 2
             to Well Lane, hero 1 closer if nobody noticed. A walk stops where a thief sees the hero
             (game/rules/watch.py) and the thieves that saw act first (game/table/jobs.py _noticed).
    blow     the same walks, but the walk that would have been seen ends one square short, out of sight; then the
             hero nearest a thief strikes and opens the fight, acting first (game/table/stage_attack.py).
    rematch  the party lost on Well Lane: the thieves ran down the well (their flee rule's landing), the heroes came
             round at half health and followed through the well; the thieves are on the record (Game.bested_by),
             so every hero acts before them (game/rules/fight.py rematch). The thieves are at full health.
"""

import copy
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from game.content.load import load
from game.content.model import Content
from game.rules import fight, notice, travel, walk, watch
from game.rules.difficulty import NEW_GAME
from game.rules.grid import distance, parse_cell
from game.state.model import Game, Seat
from game.table.cast import figure_of_hero, figure_of_person

ROOT = Path(__file__).resolve().parents[1] / "content"
THIEVES = ("nib", "gorp")
GROUP = "pie-thieves"
OPENINGS = ("saw", "blow", "rematch")
# the slice bot's walks: (seat, goal); the last one only when nobody noticed the party yet
WALKS = ((0, (8, 14)), (0, (10, 17)), (1, (11, 19)), (0, (10, 19)))
WELL = "J26"  # the way down the old well


@dataclass
class Ready:
    """The board just before the fight: who fights, who acts first, whose blow opens it."""

    game: Game
    foes: list[str]
    first: list[str]
    opener: str | None


@cache
def content_of(root: str | None = None) -> Content:
    return load(Path(root) if root else ROOT)


def prepare(content: Content, heroes, opening: str, level: str = NEW_GAME) -> Ready:
    if opening not in OPENINGS:
        raise ValueError(f"unknown opening {opening!r}: one of {', '.join(OPENINGS)}")
    game = new_game(content, heroes, level)
    if opening == "rematch":
        return _rematch(game, content)
    seen = _walk_up(game, content, heroes, stop_short=opening == "blow")
    if opening == "saw":
        return Ready(game, list(THIEVES), seen, None)
    return Ready(game, list(THIEVES), [], _nearest_hero(game, heroes))


def begin(content: Content, ready: Ready, rng) -> Game:
    game = copy.deepcopy(ready.game)
    started = fight.start(game, content, ready.foes, rng, ready.opener, tuple(ready.first))
    if isinstance(started, str):
        raise RuntimeError(f"the pie fight did not start: {started}")
    return game


def new_game(content: Content, heroes, level: str = NEW_GAME) -> Game:
    """Every person of the act where the act puts them; the heroes on the start zone's spawns, by seat; the table at
    `level`."""
    zone = content.zones["thimblewick"]
    figures = {p.id: figure_of_person(p) for p in content.act.people.values()}
    seats = []
    for n, hero in enumerate(heroes, start=1):
        sheet = content.heroes[hero]
        figures[hero] = figure_of_hero(sheet, n, zone.id, tuple(zone.spawns[n - 1]), content)
        seats.append(Seat(id=n, hero=hero, owner="host" if n == 1 else f"p{n}"))
    return Game(
        id="odds",
        world="dappled-downs",
        act=content.act.id,
        zone=zone.id,
        phase="play",
        zones_open=["thimblewick", "underburrow"],
        seats=seats,
        figures=figures,
        quests={"pie-panic": "open"},
        difficulty=level,
    )


def _walk_up(game: Game, content: Content, heroes, stop_short: bool) -> list[str]:
    """The slice bot's walks until the thieves notice a hero. Returns the thieves that saw one (none when the last
    walk was stopped short, out of their sight)."""
    for seat, goal in WALKS:
        hero = heroes[seat]
        found = walk.walk(game, content, hero, goal)
        if isinstance(found, str):
            raise RuntimeError(f"{hero} cannot walk to {goal}: {found}")
        walk.follow(game, content, hero)
        if GROUP not in notice.noticed(game, content):
            continue
        if stop_short:
            game.figures[hero].cell = found[0][-2]  # the square before the one a thief saw
            return []
        return [f.id for f in watch.who_sees(game, content) if f.group == GROUP]
    raise RuntimeError("the pie thieves never noticed the party")


def _nearest_hero(game: Game, heroes) -> str:
    """The hero nearest a thief (the first seat on a tie): the one whose blow opens the fight."""
    thieves = [game.figures[t] for t in THIEVES]

    def gap(hero: str) -> int:
        return min(distance(game.figures[hero].cell, t.cell) for t in thieves)

    return min(heroes, key=lambda h: (gap(h), heroes.index(h)))


def _rematch(game: Game, content: Content) -> Ready:
    for thief in THIEVES:
        _ran_down_the_well(game, content, thief)
    for hero in game.heroes():
        hero.hp = (hero.max_hp + 1) // 2
    found = travel.party_travel(game, content, parse_cell(WELL))
    if isinstance(found, str):
        raise RuntimeError(f"the party cannot follow down the well: {found}")
    game.bested_by = list(THIEVES)
    seen = [f.id for f in watch.who_sees(game, content) if f.group == GROUP]
    return Ready(game, list(THIEVES), seen, None)


def _ran_down_the_well(game: Game, content: Content, thief: str) -> None:
    """Where the thief's flee rule lands it: the free square nearest its "then" cell (game/rules/tactics.py)."""
    then = content.act.people[thief].flees["then"]
    dest = content.zones[then["zone"]]
    spots = walk.free_spots(game, dest, tuple(then["cell"]), ignore=(thief,))
    fig = game.figures[thief]
    fig.zone, fig.cell = dest.id, spots[0]
