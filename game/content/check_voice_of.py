"""The check of a kind's and a person's `voice_of` (game/dm/lint_voice.py): "none" (a beast: no say at all), "few"
(one of the dead: four words at most) or left out (any say).

    problems(content) -> [problem]
"""

from game.content.model import Content

VOICES = ("", "none", "few")
WHAT = '"none" (no words) or "few" (four words at most) or left out'


def problems(content: Content) -> list[str]:
    out = [
        f"kind {kind_id}: voice_of is {WHAT}, not {kind['voice_of']!r}"
        for kind_id, kind in content.kinds.items()
        if kind.get("voice_of", "") not in VOICES
    ]
    out += [
        f"{person.id}: voice_of is {WHAT}, not {person.voice_of!r}"
        for person in content.act.people.values()
        if person.voice_of not in VOICES
    ]
    return out
