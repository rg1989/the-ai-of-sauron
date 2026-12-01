"""The act's defeat setting is one the game knows (game/rules/defeat.py), and a slay act's house rules say nothing of
pages (nothing bursts into pages in it: the DM would promise a burst the board never plays).

    problems(content) -> list[str]
"""

import re

from game.content.model import Content
from game.rules.defeat import MODES

PAGE = re.compile(r"\bpages?\b", re.I)


def problems(content: Content) -> list[str]:
    act = content.act
    if act.defeat not in MODES:
        return [f'act {act.id}: defeat is "catch" or "slay", not {act.defeat!r}']
    if act.defeat != "slay":
        return []
    return [
        f'act {act.id}: house rule {n} says "page": in a slay act nothing bursts into pages'
        for n, rule in enumerate(act.house_rules, start=1)
        if PAGE.search(rule)
    ]
