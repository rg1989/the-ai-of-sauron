"""The content check of what figures see (docs/sight-and-sneak.md section 1): a kind's `cone` and a placed person's
`cone` are whole degrees from 1 to 360 (a person's `facing` is read as degrees by the loader).

    problems(content) -> [str]
"""

from game.content.model import Content

FULL = 360


def problems(content: Content) -> list[str]:
    out = [_bad(f"kind {kind_id}", kind["cone"]) for kind_id, kind in content.kinds.items() if "cone" in kind]
    out += [_bad(person.id, person.cone) for person in content.act.people.values()]
    return [problem for problem in out if problem]


def _bad(who: str, cone) -> str | None:
    if isinstance(cone, int) and not isinstance(cone, bool) and 1 <= cone <= FULL:
        return None
    return f"{who}: cone {cone} is not a number of degrees from 1 to {FULL}"
