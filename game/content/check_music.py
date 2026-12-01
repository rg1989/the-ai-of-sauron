"""A zone's music and ambience are promises the page keeps (web/js/play/music-choice.js, ambience-choice.js). The
library is the old game's layout, music/<place>/<mood>/<file>.mp3, and the ambience loops are music/ambience/<name>/:

    "music": {"place": "village", "explore": "grim", "danger": "dread", "fight": "combat", "boss": "..."}
                                    the zone: music/village/grim/ while the party explores, .../dread/ when a foe is
                                    in sight, ...; a state it does not name falls back (boss, fight, danger, explore)
    "ambience": "winter-wind"       the zone's loop, music/ambience/winter-wind/ (hushed while the party is indoors)
    "places": [{"name": "The Last Lantern", "at": "J12", "music": {...}, "ambience": "hearth"}]
                                    a named place indoors: while the party is inside its roofed building
    a cutscene's "music": {"place": "themes", "mood": "lord"}   the track it plays while it plays

A zone without music plays none (no problem), and so does every zone of a tree that has no music library at all
(music/ is git-ignored like art/: a fresh clone, a test's game root): the check then reads nothing. Once the library
is there, a music folder without a track is a problem, unless the world's music sheet
(content/worlds/<world>/music.json, made by `python -m tools.music`) plans a track for it: until the track is made
the page falls back to the next folder. An ambience name without a loop is silent, never a problem (the first
campaign's old words "meadow" and "mine"; `python -m tools.music plan` says so). A place with music or ambience of
its own stands in a roofed building (game/rules/sight.py shut_cells is the same rule of who is inside).

    MOODS                          the states of play, in fallback order from the bottom (game/rules/music_mood.py)
    folder_of(track_id, track)     the folder of a sheet's track: "<place>/<mood>", or "ambience/<mood or id>"
    planned(content_root, world)   the folders the world's sheet plans (a set; empty without a sheet)
    problems(content, art_root) -> [problem]     art_root: the folder that holds music/ (the project root)
"""

import json
from pathlib import Path

MOODS = ("explore", "danger", "fight", "boss")
KEYS = ("place", *MOODS)
AMBIENCE = "ambience"


def folder_of(track_id: str, track: dict) -> str:
    if track.get("kind") == AMBIENCE:
        return f"{AMBIENCE}/{track.get('mood') or track_id}"
    return f"{track.get('place')}/{track.get('mood')}"


def planned(content_root, world: str) -> set[str]:
    path = Path(content_root) / "worlds" / world / "music.json"
    if not path.is_file():
        return set()
    tracks = json.loads(path.read_text()).get("tracks", {})
    return {folder_of(tid, track) for tid, track in tracks.items() if isinstance(track, dict)}


def problems(content, art_root) -> list[str]:
    music_root = Path(art_root) / "music"
    if not music_root.is_dir():
        return []
    try:
        plan = planned(getattr(content, "root", ""), (getattr(content, "world", None) or {}).get("id", ""))
    except (ValueError, AttributeError) as wrong:
        return [f"music.json of {content.world.get('id')} does not read: {wrong}"]
    have = _Folders(music_root, plan)
    out = []
    for zone in content.zones.values():
        if zone.music:
            out += _block(f"zone {zone.id}", zone.music, have)
        out += _ambience(f"zone {zone.id}", getattr(zone, "ambience", ""))
        for place in zone.places:
            if "music" in place or AMBIENCE in place:
                out += _place(zone, place, have)
    return out + _scenes(getattr(content, "act", None), have)


class _Folders:
    """Which folders hold a track, or are planned to (the sheet)."""

    def __init__(self, music_root: Path, plan: set[str]):
        self.root = music_root
        self.plan = plan

    def silent(self, folder: str) -> bool:
        return folder not in self.plan and not any((self.root / folder).glob("*.mp3"))


def _place(zone, place: dict, have: _Folders) -> list[str]:
    who = f"zone {zone.id}: place {place.get('name')}"
    found = _block(who, place["music"], have) if "music" in place else []
    found += _ambience(who, place.get(AMBIENCE, ""), named=AMBIENCE in place)
    if not any(b.roofed and place["at"] in b.cells for b in zone.buildings):
        found.append(f"{who} has music of its own but stands in no roofed building")
    return found


def _ambience(who: str, name, named: bool = False) -> list[str]:
    if isinstance(name, str) and (name or not named):
        return []
    return [f"{who}: its ambience is not the name of a loop (a folder of music/ambience/)"]


def _block(who: str, music, have: _Folders) -> list[str]:
    if not isinstance(music, dict):
        return [f'{who}: music is not {{"place": ..., "explore": ...}}']
    out = [f"{who}: music has an unknown key {key!r} (it gives {', '.join(KEYS)})" for key in music if key not in KEYS]
    place = music.get("place")
    if not isinstance(place, str) or not place:
        return [*out, f"{who}: its music names no place (a folder of music/)"]
    if not isinstance(music.get("explore"), str) or not music.get("explore"):
        out.append(f"{who}: its music names no explore mood (a mood folder of music/{place}/)")
    for mood in MOODS:
        named = music.get(mood)
        if mood in music and (not isinstance(named, str) or not named):
            out.append(f"{who}: its music's {mood} is not a mood folder of music/{place}/")
        elif isinstance(named, str) and named and have.silent(f"{place}/{named}"):
            out.append(f"{who}: music/{place}/{named}/ holds no track (.mp3) and the music sheet plans none")
    return out


def _scenes(act, have: _Folders) -> list[str]:
    out = []
    for scene in getattr(act, "cutscenes", ()) or ():
        music = getattr(scene, "music", None)
        if not music:
            continue
        who = f"cutscene {scene.id}"
        place, mood = music.get("place"), music.get("mood")
        if set(music) != {"place", "mood"} or not all(isinstance(v, str) and v for v in (place, mood)):
            out.append(f'{who}: music is not {{"place": ..., "mood": ...}}')
        elif have.silent(f"{place}/{mood}"):
            out.append(f"{who}: music/{place}/{mood}/ holds no track (.mp3) and the music sheet plans none")
    return out
