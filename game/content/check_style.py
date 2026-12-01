"""The check of an act's `style` (game/rules/style.py): the DM sliders a game of it starts at, each a known slider at
a whole step 0 to 4; the adult slider past Romance (2) only in an act rated for adults. Optional: a slider the act
leaves out starts at the engine's default.

    {"permissive": 2, "adult": 3, "evil": 3, "gore": 3, "guidance": 3, "humour": 1, "detail": 2, "crude": 2}

    problems(content) -> [problem]
"""

from game.content.model import Content
from game.rules import style


def problems(content: Content) -> list[str]:
    act = content.act
    given = act.style
    if given is None:
        return []
    if not isinstance(given, dict):
        return [f"act {act.id}: style is an object of slider steps ({', '.join(s.id for s in style.SLIDERS)})"]
    found = []
    for sid, level in given.items():
        if not style.known(sid):
            found.append(f"act {act.id}: style has no slider {sid!r} ({', '.join(s.id for s in style.SLIDERS)})")
            continue
        top = style.top(content, sid)
        if not isinstance(level, int) or isinstance(level, bool) or not 0 <= level <= top:
            found.append(f"act {act.id}: style {sid} is a whole step from 0 to {top}, not {level!r}")
    return found
