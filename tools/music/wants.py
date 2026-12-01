"""What the game will ask the library for, world by world, as the page chooses (web/js/play/music-choice.js
trackFor and ambience-choice.js): for every zone and every indoor place, each state of play (explore, danger,
fight, boss: boss falls back to fight, fight to danger, danger to explore, and a place's music to its zone's), the
ambience loops, and each cutscene that names a track. One line each, said against what the library holds today and
what the sheet plans. Free: it reads files.

    lines(roots, sheet, tries) -> [str]
    asked(roots, world) -> {folder}          every folder a zone, a place or a cutscene of the world names
"""

import json

from game.content.check_music import MOODS
from tools.music.status import library_folders, status

FALLBACK = {"boss": "fight", "fight": "danger", "danger": "explore"}


def _zones(roots, world: str) -> list[dict]:
    folder = roots.zones(world)
    return [json.loads(path.read_text()) for path in sorted(folder.glob("*.json"))] if folder.is_dir() else []


def _scenes(roots, world: str) -> list[tuple[str, dict]]:
    folder = roots.acts(world)
    found = []
    for path in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        act = json.loads(path.read_text())
        found += [(act.get("id", path.stem), scene) for scene in act.get("cutscenes", []) if scene.get("music")]
    return found


def _named(music, mood):
    if isinstance(music, dict) and isinstance(music.get("place"), str) and isinstance(music.get(mood), str):
        return f"{music['place']}/{music[mood]}"
    return None


def _chain(state: str) -> list[str]:
    chain = [state]
    while chain[-1] in FALLBACK:
        chain.append(FALLBACK[chain[-1]])
    return chain


class _Library:
    """The folders that hold a track today and the sheet's plan for the rest."""

    def __init__(self, roots, sheet, tries):
        self.have = library_folders(roots)
        self.plan = {}
        for track in sheet.tracks.values():
            self.plan.setdefault(track.folder, (track, status(roots, track, tries)))

    def says(self, folder: str) -> str:
        if folder in self.have:
            count = len(self.have[folder])
            return f"plays ({count} track{'' if count == 1 else 's'})"
        if folder in self.plan:
            track, state = self.plan[folder]
            return f"{'to adopt' if track.source else 'to make'} ({track.id})"
        return "no track and none planned"

    def playing(self, place_music, zone_music, state: str) -> str | None:
        for mood in _chain(state):
            for music in (place_music, zone_music):
                folder = _named(music, mood)
                if folder in self.have:
                    return folder
        return None


def _state_line(lib: _Library, music, zone_music, state: str) -> str:
    own = _named(music, state)
    playing = lib.playing(music, zone_music, state)
    if own:
        said = lib.says(own)
        if said.startswith("plays"):
            return f"{own}: {said}"
        return f"{own}: {said}; until then {playing or 'silent'}"
    theirs = _named(zone_music, state) if zone_music is not None else None
    head = f"names none (the zone's {theirs})" if theirs else "names none"
    if not theirs and state in FALLBACK:
        head += f": falls back to {FALLBACK[state]}"
    return f"{head}; {'plays ' + playing if playing else 'silent'}"


def _music_lines(lib: _Library, music, zone_music) -> list[str]:
    if not music:
        return ["    music    none: silent" if zone_music is None else "    music    none of its own: the zone's"]
    return [f"    {state:<8} {_state_line(lib, music, zone_music, state)}" for state in MOODS]


def _ambience_line(lib: _Library, name, indoors: bool) -> str:
    if not name:
        return "    ambience none"
    folder = f"ambience/{name}"
    said = lib.says(folder)
    if said == "no track and none planned":
        said = "no loop and none planned: silent"
    elif not said.startswith("plays"):
        said += "; until then silent"
    return f"    ambience {name}: {said}" + (" (the zone's loop is muffled indoors)" if indoors else "")


def _zone_lines(lib: _Library, zone: dict) -> list[str]:
    music, ambience = zone.get("music") or {}, zone.get("ambience") or ""
    out = [f"  zone {zone.get('id')} (music {music.get('place', 'none')}, ambience {ambience or 'none'})"]
    out += _music_lines(lib, music, None) + [_ambience_line(lib, ambience, False)]
    for place in zone.get("places", []):
        if "music" in place or "ambience" in place:
            out.append(f"  place {place.get('name')} (indoors)")
            out += _music_lines(lib, place.get("music"), music)
            out.append(_ambience_line(lib, place.get("ambience"), True))
    return out


def lines(roots, sheet, tries) -> list[str]:
    lib = _Library(roots, sheet, tries)
    out = []
    for zone in _zones(roots, sheet.world):
        out += _zone_lines(lib, zone)
    scenes = _scenes(roots, sheet.world)
    for act, scene in scenes:
        folder = f"{scene['music'].get('place')}/{scene['music'].get('mood')}"
        said = lib.says(folder)
        said = f"{said}: silent" if said == "no track and none planned" else said
        out.append(f"  cutscene {scene.get('id')} (act {act}): {folder}: {said}")
    if not scenes:
        out.append("  no cutscene names a track of its own")
    return out


def asked(roots, world: str) -> set[str]:
    found = set()
    for zone in _zones(roots, world):
        for holder in [zone, *zone.get("places", [])]:
            found |= {_named(holder.get("music"), mood) for mood in MOODS} - {None}
            if holder.get("ambience"):
                found.add(f"ambience/{holder['ambience']}")
    for _act, scene in _scenes(roots, world):
        found.add(f"{scene['music'].get('place')}/{scene['music'].get('mood')}")
    return found
