"""A quest's `done` rule names things that exist (game/rules/quests.py): one rule of gone, enter, holds, quests,
unlocked or told; a gone figure is a creature the act places (or a kind of the catalogue the act places or the DM
may spawn), an entered zone is a built zone of the act, a held thing an item of the catalogue, a quest another
quest of the act, an unlocked door one door of the act's built zones with a story lock (game/rules/doors.py).

    problems(content) -> list[str]
"""

from game.content.model import Content
from game.rules import doors
from game.rules.quests import RULES


def problems(content: Content) -> list[str]:
    out = []
    ids = [q.get("id") for q in content.act.quests]
    for quest in content.act.quests:
        if "done" in quest:
            out += [f"quest {quest.get('id')}: {p}" for p in _rule(content, quest, ids)]
    out += [f"quest {qid}: two quests have this id" for qid in sorted({i for i in ids if ids.count(i) > 1})]
    return out


def _rule(content: Content, quest: dict, ids: list) -> list[str]:
    rule = quest["done"]
    if not isinstance(rule, dict) or len(rule) != 1 or next(iter(rule)) not in RULES:
        return [f"done is one of {', '.join(RULES)} (one of them), not {rule!r}"]
    kind, value = next(iter(rule.items()))
    if kind == "told":
        return [] if value is True else ["done told is true"]
    if kind == "enter":
        return [] if value in _built(content) else [f"done enter: {value} is no built zone of the act"]
    if kind == "unlocked":
        return _unlocked(content, value)
    if not isinstance(value, list) or not value:
        return [f"done {kind} is a list of at least one name"]
    wrong = _names(content, kind, quest.get("id"), ids)
    return [f"done {kind}: {name} {wrong[1]}" for name in value if name not in wrong[0]]


def _names(content: Content, kind: str, own: str, ids: list) -> tuple[set, str]:
    """The names a list rule may give, and what to say of one it may not."""
    if kind == "gone":
        return _creatures(content), "is no creature the act places nor a kind it can spawn"
    if kind == "holds":
        return set(content.items), "is no item of the catalogue"
    return set(ids) - {own}, "is no other quest of the act"


def _creatures(content: Content) -> set[str]:
    placed = {p.id for p in content.act.people.values() if p.kind in content.kinds}
    kinds = {p.kind for p in content.act.people.values() if p.kind in content.kinds}
    kinds |= {key for key, kind in content.kinds.items() if kind.get("spawnable")}
    return placed | kinds


def _built(content: Content) -> set[str]:
    return {entry["zone"] for entry in content.act.zones if entry["zone"] in content.zones}


def _unlocked(content: Content, door) -> list[str]:
    """One door of the act's built zones whose story lock a key or its keeper opens (game/rules/doors.py)."""
    found = doors.named(content, str(door)) if isinstance(door, str) else []
    if len(found) == 1:
        return []
    if len(found) > 1:
        return [f"done unlocked: {door} names a door in several zones: name it by its square"]
    return [f"done unlocked: {door} is no door of the act that a key or its keeper opens"]
