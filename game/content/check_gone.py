"""A creature's own words for its end (docs/notes/crypt-fixes.md, piece 2): a person the act places may say
`"gone": {"slain": "is destroyed", "rested": "has made her bargain and is gone"}`, the words that follow its name
in the DM's facts, the aftermath, the BOARD's gone row and the lint (game/rules/defeat.py `own_words`). Only the
statuses of the act's own defeat mode (catch: caught; slay: slain, rested), each a few words; only a creature of
the catalogue, since a person is never slain, caught or at rest (game/rules/catch.py `catchable`).

    problems(content) -> list[str]
"""

from game.content.model import Content
from game.rules import defeat

STATUSES = {"catch": ("caught",), "slay": ("slain", "rested")}


def problems(content: Content) -> list[str]:
    allowed = STATUSES[defeat.mode(content)]
    out = []
    for person in content.act.people.values():
        if not person.gone:
            continue
        if not isinstance(person.gone, dict):
            out.append(f"{person.id}: gone is an object of a status and its words, not {person.gone!r}")
            continue
        if person.kind not in content.kinds:
            out.append(
                f"{person.id}: gone is for a creature of the catalogue; a person (kind {person.kind}) is never slain "
                "or at rest"
            )
            continue
        out += _words(person, allowed)
    return out


def _words(person, allowed: tuple[str, ...]) -> list[str]:
    out = []
    for status, words in person.gone.items():
        if status == "cue" and "rested" in allowed:
            out += _cue(person.id, words)
        elif status not in allowed:
            out.append(f"{person.id}: gone names {status}, not a way this story ends a creature ({', '.join(allowed)})")
        elif not isinstance(words, str) or not words.strip():
            out.append(f"{person.id}: gone's {status} is a few words after the name, not {words!r}")
    return out


def _cue(pid: str, cue) -> list[str]:
    if cue in defeat.REST_CUES:
        return []
    return [f"{pid}: gone's cue is how its rested end is shown ({', '.join(defeat.REST_CUES)}), not {cue!r}"]
