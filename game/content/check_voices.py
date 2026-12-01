"""Voices: every voice in catalog/voices.json is a Kokoro voice with a sane language and speed, the narrator has one,
and no two speakers who can be heard in one zone share a base voice (docs: voices-stt 6.7). The same voices on
ElevenLabs are checked by game/content/check_voices_eleven.py.

    problems(content, voices_file) -> list[str]
    kokoro_ids(voices_file) -> set[str]       the voice ids in Kokoro's voices file (an npz archive: one <id>.npy each)
    speakers(content, zone_id) -> dict        speaker -> voice key, for everyone who can speak in that zone

Who can be heard in a zone: the narrator, every ready hero (any of them may be played), everyone who follows the
party, every kind the DM may spawn, the people placed there, and the people whose flee rule ends there. A blend
"a+b" counts as both of its base voices.
"""

import zipfile
from pathlib import Path

from game.content import check_voices_eleven
from game.content.model import Content

LANGS = {"en-us", "en-gb"}


def kokoro_ids(voices_file) -> set[str]:
    with zipfile.ZipFile(voices_file) as archive:
        return {Path(name).stem for name in archive.namelist() if name.endswith(".npy")}


def problems(content: Content, voices_file) -> list[str]:
    eleven = check_voices_eleven.problems(content)  # every voice also has an ElevenLabs voice
    try:
        known = kokoro_ids(voices_file)
    except (OSError, zipfile.BadZipFile) as bad:
        return [f"voices: cannot read Kokoro's voices file {voices_file} ({bad})", *eleven]
    out = eleven
    narrator = content.world.get("narrator", {}).get("voice")
    if narrator not in content.voices:
        out.append(f"world: the narrator's voice {narrator} is not in catalog/voices.json")
    for key, voice in content.voices.items():
        out += voice_problems(key, voice.get("kokoro", {}), known)
    return out + shared_problems(content)


def voice_problems(key: str, kokoro: dict, known: set[str]) -> list[str]:
    out = [f"voice {key}: Kokoro has no voice {base}" for base in bases(kokoro.get("voice", "")) if base not in known]
    if kokoro.get("lang") not in LANGS:
        out.append(f"voice {key}: lang {kokoro.get('lang')!r} is not en-us or en-gb")
    if not 0.5 <= float(kokoro.get("speed", 0)) <= 2.0:
        out.append(f"voice {key}: speed {kokoro.get('speed')} is not between 0.5 and 2.0")
    return out


def bases(voice: str) -> list[str]:
    return [part.strip() for part in voice.split("+") if part.strip()] or [voice]


def speakers(content: Content, zone_id: str) -> dict[str, str]:
    act = content.act
    found = {"narrator": content.world.get("narrator", {}).get("voice")}
    found |= {hero_id: sheet.get("voice") for hero_id, sheet in content.heroes.items()}
    found |= {f"a spawned {key}": kind.get("voice") for key, kind in content.kinds.items() if kind.get("spawnable")}
    for person in act.people.values():
        flees_here = bool(person.flees) and person.flees["then"]["zone"] == zone_id
        if person.follows == "party" or person.zone == zone_id or flees_here:
            found[person.id] = person.voice
    return found


def shared_problems(content: Content) -> list[str]:
    """One problem for each group of speakers that share a base voice, naming the zones where they meet."""
    clashes: dict[tuple, list[str]] = {}
    for zone_id in content.zones:
        by_base: dict[str, list[str]] = {}
        for speaker, key in speakers(content, zone_id).items():
            for base in bases(content.voices.get(key, {}).get("kokoro", {}).get("voice", "")):
                if base:
                    by_base.setdefault(base, []).append(speaker)
        for base, names in by_base.items():
            if len(names) > 1:
                clashes.setdefault((base, tuple(sorted(names))), []).append(zone_id)
    return [
        f"voices: {', '.join(names)} share the voice {base} in {', '.join(zones)}"
        for (base, names), zones in clashes.items()
    ]
