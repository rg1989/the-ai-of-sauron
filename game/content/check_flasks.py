"""A kind's `tags` and an item's `thrown_at` (game/rules/flasks.py): a kind's tags are a list of plain words
("undead"); an item's thrown_at names the tags it harms (a non-empty list of words), its damage in dice ("2d8"), a
damage type and a range in squares from 1.

    problems(content) -> list[str]
"""

import re

from game.content.model import Content

WORD = re.compile(r"^[a-z][a-z-]*$")
DICE = re.compile(r"^\d+d\d+(?:[+-]\d+)?$")


def problems(content: Content) -> list[str]:
    out = []
    for kind_id, kind in content.kinds.items():
        tags = kind.get("tags")
        if tags is not None and not _words(tags):
            out.append(f"kind {kind_id}: tags is a list of plain words (undead), not {tags!r}")
    for item_id, item in content.items.items():
        rule = (item.get("stats") or {}).get("thrown_at")
        if rule is not None:
            out += [f"item {item_id}: thrown_at {p}" for p in _rule(rule)]
    return out


def _words(tags) -> bool:
    return isinstance(tags, list) and bool(tags) and all(isinstance(t, str) and WORD.match(t) for t in tags)


def _rule(rule) -> list[str]:
    if not isinstance(rule, dict):
        return [f"is {{tags, damage, type, range}}, not {rule!r}"]
    out = []
    if not _words(rule.get("tags")):
        out.append(f"tags is a list of plain words, not {rule.get('tags')!r}")
    if not isinstance(rule.get("damage"), str) or not DICE.match(rule["damage"]):
        out.append(f"damage is dice (2d8), not {rule.get('damage')!r}")
    if not isinstance(rule.get("type"), str) or not rule["type"]:
        out.append("type is a damage type (radiant)")
    if not isinstance(rule.get("range"), int) or rule["range"] < 1:
        out.append(f"range is a number of squares from 1, not {rule.get('range')!r}")
    return out
