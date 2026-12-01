"""Voices on ElevenLabs: every voice in catalog/voices.json has an "elevenlabs" entry beside its Kokoro voice, with a
voice id of ElevenLabs' form (20 letters and digits) and a speed ElevenLabs takes, and no two speakers who can be
heard in one zone share an ElevenLabs voice (as game/content/check_voices.py holds for Kokoro). Called from
check_voices.problems, so `python -m game.content check` says it.

    problems(content) -> list[str]
"""

import re

from game.content import check_voices
from game.content.model import Content

VOICE_ID = re.compile(r"^[A-Za-z0-9]{20}$")
SPEED_MIN, SPEED_MAX = 0.7, 1.2  # ElevenLabs' voice_settings.speed
DIRECTION = re.compile(r"[A-Za-z][A-Za-z ]{0,28}")  # a standing direction tag: "strong German accent"


def problems(content: Content) -> list[str]:
    out = []
    for key, voice in content.voices.items():
        out += voice_problems(key, voice.get("elevenlabs"))
    return out + shared_problems(content)


def voice_problems(key: str, eleven) -> list[str]:
    if not isinstance(eleven, dict):
        return [f"voice {key}: no ElevenLabs voice (an 'elevenlabs' entry with its voice id)"]
    out = []
    voice_id = eleven.get("id")
    if not isinstance(voice_id, str) or not VOICE_ID.match(voice_id):
        out.append(f"voice {key}: ElevenLabs voice id {voice_id!r} is not 20 letters and digits")
    speed = eleven.get("speed")
    if speed is not None and not (isinstance(speed, int | float) and SPEED_MIN <= speed <= SPEED_MAX):
        out.append(f"voice {key}: ElevenLabs speed {speed} is not between {SPEED_MIN} and {SPEED_MAX}")
    direction = eleven.get("direction")
    if direction is not None and not (isinstance(direction, str) and DIRECTION.fullmatch(direction)):
        out.append(f"voice {key}: ElevenLabs direction {direction!r} is not a few plain words (under 30 letters)")
    return out


def shared_problems(content: Content) -> list[str]:
    """One problem for each group of speakers that share an ElevenLabs voice, naming the zones where they meet."""
    clashes: dict[tuple, list[str]] = {}
    for zone_id in content.zones:
        by_id: dict[str, list[str]] = {}
        for speaker, key in check_voices.speakers(content, zone_id).items():
            eleven = content.voices.get(key, {}).get("elevenlabs") or {}
            if eleven.get("id"):
                by_id.setdefault(eleven["id"], []).append(speaker)
        for voice_id, names in by_id.items():
            if len(names) > 1:
                clashes.setdefault((voice_id, tuple(sorted(names))), []).append(zone_id)
    return [
        f"voices: {', '.join(names)} share the ElevenLabs voice {voice_id} in {', '.join(zones)}"
        for (voice_id, names), zones in clashes.items()
    ]
