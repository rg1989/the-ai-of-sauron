"""A beaten party wakes at the act's refuge: `"refuge": {"zone", "place", "line"}` (docs/contracts.md section 1.2).

When a fight ends with every hero down in an act that has a refuge (game/table/creatures.py close_fight), the fight
is finished first with the refuge's rule (game/rules/fight.py finish: each hero comes round at 1 HP, its own rise
cue, and no rematch is recorded). Then:

    carried(stage) -> [facts]     the party (the heroes on the party's zone by seat, then whoever follows the party)
                                  is put on the free squares nearest the refuge's place, the nearest first; one
                                  travel cue shows it (the board fades the party out, and a new zone is a new board);
                                  Game.defeats goes up by one; the refuge's `line` is then said by the narrator
                                  word for word (the final play: given to the DM among the facts, it was left
                                  out of the DM's own two lines); the facts are what the DM's aftermath tells
    place_cell(zone, name) -> Cell | None    the square of a named place of the zone (game/dm/board_text.py
                                  named_places: its areas, objects, doors, buildings and sets), any case
"""

from game.dm.board_text import named_places
from game.rules import doors
from game.rules.walk import free_spots
from game.state.model import Figure, Game

ROOM_FOR = 4  # heroes a refuge's place must have free squares for (game/content/check_refuge.py)
NEAR = 4  # squares from the place a free square may be, for the check


def place_cell(zone, name: str):
    wanted = str(name).strip().lower()
    return next((cell for place, cell in named_places(zone) if place.lower() == wanted), None)


def carried(stage) -> list[str]:
    game, content = stage.game, stage.content
    refuge = content.act.refuge
    zone = content.zones[refuge["zone"]]
    party = party_of(game)
    spots = free_spots(game, zone, place_cell(zone, refuge["place"]), ignore={f.id for f in party})
    for fig, spot in zip(party, spots, strict=False):
        fig.zone, fig.cell = zone.id, spot
    if game.zone != zone.id:
        game.noticed = []  # a new zone is watched afresh (game/rules/travel.py)
        game.rested = False
    doors.switch_zone(game, zone.id)
    game.zone = zone.id
    game.defeats += 1
    stage.cue("travel", who=[f.id for f in party], to=zone.id, refuge=True)
    line = " ".join(str(refuge.get("line") or "").split())
    if line:
        stage.line("narrator", line)
    return _facts(game, line, refuge["place"], zone.name)


def party_of(game: Game) -> list[Figure]:
    """Every hero on the party's zone (by seat), then every figure there that follows the party."""
    here = [f for f in game.figures.values() if f.zone == game.zone and f.status == "here"]
    heroes = sorted((f for f in here if f.side == "hero"), key=lambda f: (f.seat is None, f.seat or 0, f.id))
    return heroes + [f for f in here if f.side != "hero" and f.follows == "party"]


def _facts(game: Game, line: str, place: str, zone_name: str) -> list[str]:
    times = game.defeats
    count = (
        "It is the first time the party was beaten." if times == 1 else f"The party has been beaten {times} times now."
    )
    woke = f"They wake at {place} in {zone_name}, each hero with 1 hit point."
    told = f'The narrator has just said, word for word: "{line}" (LAST LINES): never say it again.' if line else ""
    return [fact for fact in ("Every hero went down: the party was beaten.", woke, told, count) if fact]
