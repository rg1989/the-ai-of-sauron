"""Saving and loading a game: the whole Game tree as plain JSON (saves/<game>.json; the caller gives the path).

A save writes a temporary file beside the target and then replaces it in one step (os.replace), so a crash never
leaves half a save. A load rebuilds every nested dataclass, with cells as (x, y) tuples. A save without a
difficulty loads a lobby at "story" (a new game's level) and a game in play at "standard" (its figures hold the
numbers it began with). A save without a mode (from before the menu) is multiplayer, the model's default.
"""

import json
import os
import tempfile
from dataclasses import asdict
from pathlib import Path

from game.state.model import Attack, Fight, Figure, Game, GroundItem, Held, Line, Seat

# A save made before the difficulty existed (game/rules/difficulty.py): a lobby loads as the menu at server start
# (game/table/setup.py at_start) and starts where a fresh server does; a game in play
# carries in its figures the numbers it began with (the thieves' AC 7, claws -3 since 2026-11-15 18:55), so it keeps
# them as they are: "story" would ease them twice.
OLD_LOBBY = "story"
OLD_PLAY = "standard"


def save(game: Game, path) -> None:
    save_data(asdict(game), path)


def save_data(data: dict, path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            json.dump(data, out, ensure_ascii=False, indent=1)
        os.replace(temp, path)
    except BaseException:
        if os.path.exists(temp):
            os.unlink(temp)
        raise


def load(path) -> Game:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return game_from(data)


def game_from(data: dict) -> Game:
    """A Game from its JSON form (what save writes)."""
    fight = data.get("fight")
    return Game(
        **{
            **data,
            "seats": [Seat(**s) for s in data.get("seats", [])],
            "figures": {fid: figure_from(f) for fid, f in data.get("figures", {}).items()},
            "ground": [ground_from(g) for g in data.get("ground", [])],
            "fight": Fight(**fight) if fight else None,
            "doors_open": [_cell(c) for c in data.get("doors_open", [])],
            "doors_open_by_zone": {
                z: [_cell(c) for c in cells] for z, cells in data.get("doors_open_by_zone", {}).items()
            },
            "log": [Line(**line) for line in data.get("log", [])],
            "difficulty": data.get("difficulty") or _old_level(data),
        }
    )


def _old_level(data: dict) -> str:
    return OLD_LOBBY if data.get("phase", "lobby") == "lobby" else OLD_PLAY


def figure_from(data: dict) -> Figure:
    return Figure(
        **{
            **data,
            "cell": _cell(data["cell"]),
            "attacks": [Attack(**a) for a in data.get("attacks", [])],
            "holds": _held(data.get("holds", {})),
            "wears": _held(data.get("wears", {})),
            "pack": [Held(**held) for held in data.get("pack", [])],
            "used": {str(k): int(v) for k, v in data.get("used", {}).items()},
        }
    )


def ground_from(data: dict) -> GroundItem:
    return GroundItem(**{**data, "cell": _cell(data["cell"])})


def _held(data: dict) -> dict[str, Held]:
    return {slot: Held(**value) for slot, value in data.items()}


def _cell(value) -> tuple[int, int]:
    return int(value[0]), int(value[1])
