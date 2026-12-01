"""The check of a romance's `limit` (game/table/romance_pace.py): "warm" or "close", as far as the bond with that
person ever goes, or left out (the whole ladder, to lover).

    problems(content) -> [problem]
"""

from game.content.model import Content
from game.state.romance import LIMITS


def problems(content: Content) -> list[str]:
    out = []
    quest_ids = {q.get("id") for q in content.act.quests}
    for person in content.act.people.values():
        romance = person.romance if isinstance(person.romance, dict) else {}
        if "limit" in romance and romance["limit"] not in LIMITS:
            out.append(
                f"{person.id}: romance limit is warm or close (as far as the bond goes), not {romance['limit']!r}"
            )
        if "limit_until" in romance:
            until = romance["limit_until"]
            if not isinstance(until, dict) or set(until) != {"quest"} or until["quest"] not in quest_ids:
                out.append(f"{person.id}: romance limit_until must be {{'quest': '<quest id>'}} naming a quest")
    return out
