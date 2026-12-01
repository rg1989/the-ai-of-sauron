"""A table in play on the real Thimblewick for the life tests (docs/decisions.md sections 2 and 2a).

Where the heroes stand decides whom the party sees: the Mayor (V17) alone from SQUARE; nobody but the party from
NOWHERE; Nib (K23) and Gorp (M24) alone from WELL_LANE_NORTH. Folio stands by the heroes (he is an eye too).
"""

import random

from game.decide.fake import FakeDecider
from game.rules.grid import parse_cell
from tests.table.real_world import real_game
from tests.table.tables import Screens, make_table

SQUARE = ({"roman": "Y16", "nina": "Z16"}, "Z15")
NOWHERE = ({"roman": "C3", "nina": "D3"}, "E3")
WELL_LANE_NORTH = ({"roman": "J17", "nina": "K17"}, "J18")


def choice(option: str) -> dict:
    return {"type": "choice", "choice": option, "probabilities": {option: 1.0}}


def life_table(tmp_path, decider=None, where=SQUARE, noticed=("pie-thieves",), online=True):
    """(table, screens): a game in play with the heroes `where`, both screens online (unless `online` is False)."""
    table = make_table(tmp_path, rng=random.Random(3), mode=None)
    table.decider = decider if decider is not None else FakeDecider()
    heroes, folio = where
    game = real_game(heroes)
    game.figures["folio"].cell = parse_cell(folio)
    game.noticed = list(noticed)
    with table.lock:
        table.game = game
    screens = Screens(table) if online else None
    return table, screens


def cues(screens, cue: str | None = None) -> list[dict]:
    screens.drain()
    beats = [b for b in screens.beats["host"] if b.get("kind") == "cue"]
    return [b for b in beats if cue is None or b.get("cue") == cue]


def quiet(screens, what: str) -> list[dict]:
    screens.drain()
    return [b for b in screens.beats["host"] if b.get("kind") == "state" and b.get("what") == what]


def cells(table) -> dict:
    return {fid: fig.cell for fid, fig in table.game.figures.items()}
