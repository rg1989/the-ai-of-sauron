"""Saved games kept apart from the game in play (owner, 2026-11-22): any number of them, each under the characters
it plays, so a new adventure never destroys an old one. The game in play is still <saves>/current.json, written on
every change (game/table/table.py); a save is a copy of it in <saves>/slots/<id>.json, made by the host (Save in
the game menu) or by a new adventure started over a game in play.

A save's name is fixed, never typed: "<story> - <zone> - <date> <time>". The load screen shows the saves grouped
by character (a hero's own name: two characters of one hero model are two groups), newest first.

    write(saves, game, content, now=None) -> meta    meta: {id, name, story, zone, characters, heroes, act, game,
                                                      saved_at}
    listing(saves) -> [{character, saves: [meta]}]   newest group first, newest save first
    newest(saves) -> meta | None                      the newest save of all (the title's Continue)
    read(saves, slot_id) -> Game                      an unknown id or a bad name is Refused (400)
"""

import json
import re
import time
import uuid
from dataclasses import asdict
from pathlib import Path

from game.content.model import Content
from game.state import store
from game.state.model import Game
from game.table.errors import BAD_INPUT, Refused

FOLDER = "slots"
SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,80}$")
NO_SAVE = "There is no such save."


def characters(game: Game) -> list[str]:
    """The names of the heroes the seats play, in seat order."""
    seats = sorted(game.seats, key=lambda s: s.id)
    return [game.figures[s.hero].name for s in seats if s.hero in game.figures]


def write(saves, game: Game, content: Content, now: float | None = None) -> dict:
    at = time.time() if now is None else now
    stamp = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(at))
    zone = content.zones.get(game.zone)
    story = content.act.name
    meta = {
        "id": f"{time.strftime('%Y%m%d-%H%M%S', time.localtime(at))}-{_safe(game.id)}-{uuid.uuid4().hex[:6]}",
        "name": f"{story} - {zone.name if zone else game.zone} - {stamp}",
        "story": story,
        "zone": zone.name if zone else game.zone,
        "characters": characters(game),
        "heroes": [s.hero for s in sorted(game.seats, key=lambda s: s.id) if s.hero in game.figures],  # portraits
        "act": game.act,  # the story's card: its cover and name on the Load screen (ui/saves-screen.js)
        "game": game.id,  # a screen that played this game takes it up again after a restart (ui/offline.js)
        "saved_at": at,
    }
    path = _path(saves, meta["id"])
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part")
    part.write_text(json.dumps({"meta": meta, "game": asdict(game)}, ensure_ascii=False))
    part.replace(path)
    return meta


def listing(saves) -> list[dict]:
    groups: dict[str, list[dict]] = {}
    for path in sorted((Path(saves) / FOLDER).glob("*.json")):
        meta = _meta(path)
        for name in (meta or {}).get("characters") or []:
            groups.setdefault(name, []).append(meta)
    out = [{"character": name, "saves": sorted(metas, key=_when, reverse=True)} for name, metas in groups.items()]
    return sorted(out, key=lambda g: _when(g["saves"][0]), reverse=True)


def newest(saves) -> dict | None:
    """The newest save of all, or None."""
    metas = [m for m in (_meta(p) for p in (Path(saves) / FOLDER).glob("*.json")) if m]
    return max(metas, key=_when) if metas else None


def read(saves, slot_id: str) -> Game:
    if not SAFE_ID.match(str(slot_id or "")):
        raise Refused(BAD_INPUT, NO_SAVE)
    path = _path(saves, slot_id)
    if not path.is_file():
        raise Refused(BAD_INPUT, NO_SAVE)
    return store.game_from(json.loads(path.read_text())["game"])


def _meta(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text()).get("meta")
    except (OSError, ValueError, AttributeError):
        return None  # a broken file is left out of the list


def _when(meta: dict) -> float:
    return float(meta.get("saved_at") or 0)


def _path(saves, slot_id: str) -> Path:
    return Path(saves) / FOLDER / f"{slot_id}.json"


def _safe(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "-", text)[:40]
