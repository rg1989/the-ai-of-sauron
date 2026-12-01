"""A fight of any campaign set up for counting (tools/odds.py --campaign): the act's people where the act puts them,
two of its ready heroes, and the named foes (people of the act on the foe side, in one zone). The heroes are placed
by the foe's own facing, so the count needs no walk the act's map may not allow:

    blow   hero 1 on the square right behind the first foe, hero 2 on the next free square next to that foe (the
           nearest to hero 1, then row by row): they came up unseen, and hero 1's blow opens the fight, acting first
           (game/table/stage_attack.py)
    saw    both two squares off on the same side, hero 1 straight behind: the foes saw them come and act first
           (game/table/jobs.py _noticed)

The squares come from game/rules/walk.py free_spots (walkable, nobody on it, not a way out), searched from that
square behind the foe; the count is tools/odds_fight.py play with the seeded dice of the pie fight.

    campaign_of(root, act) -> Content          that act's campaign (loaded once)
    prepare_campaign(content, heroes, foes, opening, level="story", party=TODAY) -> Ready (tools/odds_setup.py)
    count_campaign(content, heroes, foes, opening, policy, fights, seed, level="story", party=TODAY) -> Tally

`party` (tools/odds_party.py): the heroes' level, the act's people who fight beside them (they stand with the
heroes), and with `moved` the foes where their story moves send them, on the foe side. One hero or two.
"""

import math
import random
from functools import cache
from pathlib import Path

from game.content.load import load
from game.content.model import Content
from game.rules.difficulty import NEW_GAME
from game.rules.grid import distance
from game.rules.walk import free_spots
from game.state.model import Game, Seat
from game.table.cast import figure_of_hero, figure_of_person
from tools.odds_fight import Tally, play
from tools.odds_party import TODAY, join, move_foes, sheets_at
from tools.odds_policy import POLICIES
from tools.odds_setup import ROOT, Ready, begin

OPENINGS = ("blow", "saw")
STAND_OFF = {"blow": 1, "saw": 2}  # squares between the first foe and the heroes


@cache
def campaign_of(root: str | None, act: str) -> Content:
    return load(Path(root) if root else ROOT, act=act)


def prepare_campaign(content: Content, heroes, foes, opening: str, level: str = NEW_GAME, party=TODAY) -> Ready:
    if opening not in OPENINGS:
        raise SystemExit(f"--campaign counts the openings {', '.join(OPENINGS)}, not {opening!r}")
    where = move_foes(content, foes) if party.moved else None
    people = _foes_of(content, foes, where)
    zone = where[people[0].id][0] if where else people[0].zone
    game = new_game(content, heroes, zone, level, party)
    _place(game, foes, where)
    _stand(game, content, (*heroes, *party.friends), game.figures[people[0].id], STAND_OFF[opening])
    if opening == "blow":
        return Ready(game, list(foes), [], heroes[0])
    return Ready(game, list(foes), list(foes), None)


def count_campaign(
    content, heroes, foes, opening: str, policy: str, fights: int, seed, level=NEW_GAME, party=TODAY
) -> Tally:
    """As tools/odds_fight.py count: one seeded dice a line, the seed and the line's names, never the level."""
    ready = prepare_campaign(content, tuple(heroes), tuple(foes), opening, level, party)
    rng = random.Random(f"{seed}/{'+'.join(heroes)}/{opening}/{policy}")
    tally = Tally()
    for _ in range(fights):
        tally.add(play(begin(content, ready, rng), content, POLICIES[policy], rng))
    return tally


def _foes_of(content: Content, foes, where=None) -> list:
    """The act's people who fight; `where` (moved): they stand there and fight whatever their side is."""
    people = content.act.people
    out = []
    for foe in foes:
        if foe not in people:
            raise SystemExit(f"The act {content.act.id} places nobody called {foe!r} (it places {', '.join(people)}).")
        if people[foe].side != "foe" and not (where and people[foe].side == "neutral"):
            raise SystemExit(f"{foe} is on the {people[foe].side} side: only a foe fights.")
        out.append(people[foe])
    zones = {where[p.id][0] for p in out} if where else {person.zone for person in out}
    if len(zones) > 1 or not zones & set(content.zones):
        raise SystemExit(f"The foes {', '.join(foes)} must stand in one built zone (they are in {', '.join(zones)}).")
    return out


def new_game(content: Content, heroes, zone_id: str, level: str = NEW_GAME, party=TODAY) -> Game:
    """Every person of the act where the act puts them; the heroes on the zone's spawns, by seat (moved by _stand),
    at the party's level; its friends follow the party."""
    zone = content.zones[zone_id]
    figures = {p.id: figure_of_person(p) for p in content.act.people.values()}
    sheets = sheets_at(content, heroes, party.level)
    seats = []
    for n, hero in enumerate(heroes, start=1):
        figures[hero] = figure_of_hero(sheets[hero], n, zone.id, tuple(zone.spawns[n - 1]), content)
        seats.append(Seat(id=n, hero=hero, owner="host" if n == 1 else f"p{n}"))
    for fid in party.friends:
        if fid in figures:
            figures[fid].zone = zone.id
    world = content.world.get("id", "")
    game = Game(
        id="odds",
        world=world,
        act=content.act.id,
        zone=zone.id,
        phase="play",
        zones_open=[zone.id],
        seats=seats,
        figures=figures,
        quests={},
        difficulty=level,
        sheets=sheets if party.level > 1 else {},
    )
    join(game, party.friends)
    return game


def _place(game: Game, foes, where) -> None:
    """The foes where their story moves send them (`where`), on the foe side."""
    for foe in foes if where else ():
        fig = game.figures[foe]
        fig.zone, fig.cell = where[foe]
        fig.side = "foe"


def behind(foe, steps: int) -> tuple[int, int]:
    """The square `steps` behind a figure, by its facing (0 north, 90 east, 180 south)."""
    turn = math.radians(foe.facing)
    x, y = foe.cell
    return (x - round(math.sin(turn)) * steps, y + round(math.cos(turn)) * steps)


def _stand(game: Game, content: Content, heroes, foe, off: int) -> None:
    zone = content.zones[foe.zone]
    spots = [c for c in free_spots(game, zone, behind(foe, off), ignore=heroes) if distance(c, foe.cell) == off]
    if len(spots) < len(heroes):
        raise SystemExit(f"There are not {len(heroes)} free squares {off} from {foe.id} for the heroes.")
    for hero, cell in zip(heroes, spots, strict=False):
        game.figures[hero].cell = cell
