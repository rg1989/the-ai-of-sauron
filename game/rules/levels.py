"""Levels by milestone (docs/heroes.md sections 4 and 5): when the party levels, and what one level gives.

    milestone(game, content) -> int        the level the act's milestones give the party now (1 when none)
    due(game, content, sheet) -> bool       the hero's next level is due: below the milestone, no picks waiting
    waiting(game, content, sheet) -> str | None   the hint when the next level is held back by picks not made:
                                            "Level 3 is waiting: make your level 2 choices first"
    level_up(sheet, content) -> dict        one level, applied to the sheet: {"level", "gains": [lines], "pending"}

A milestone is {"level": 2, "pages": N} (that many pages home), {"level": 4, "enter": "<zone>"} (the party has been
there) or {"level": 3, "quest": "<quest id>"} (that quest is done: game/rules/quests.py progress). A level gives
what the class table gives (SRD 5.2.1): the fixed hit points (half the Hit Die plus one, plus the Constitution
modifier, a dwarf's one more), one more Hit Die, the proficiency bonus by level, the table's features at that level
and the subclass's (at level 3 the SRD's one subclass), growing uses and dice ("grow" entries), the spell slots of
the class table, and the book's picks (the class's choices, more cantrips, more prepared spells, a wizard's
spellbook spells: game/rules/spell_picks.py), which wait in `pending` (game/rules/picks.py) until the player makes
them. One level at a time: a hero with picks waiting levels no further until they are made.
"""

from game.content.model import Content
from game.rules import picks, quests, spell_picks, spellbook
from game.rules.features import klass_of
from game.rules.sheet import hit_die, max_hp, prof_of
from game.state.model import Game

TOP_LEVEL = 4  # the old world's milestones stopped at 4 (docs/heroes.md)


def milestone(game: Game, content: Content) -> int:
    level = 1
    for stone in content.act.levels:
        if reached(game, stone):
            level = max(level, int(stone["level"]))
    return min(level, TOP_LEVEL)


def reached(game: Game, stone: dict) -> bool:
    return quests.progress(game, stone)


def due(game: Game, content: Content, sheet: dict) -> bool:
    if sheet.get("pending"):
        return False
    return int(sheet.get("level", 1)) < milestone(game, content)


def waiting(game: Game, content: Content, sheet: dict) -> str | None:
    level = int(sheet.get("level", 1))
    if not sheet.get("pending") or level >= milestone(game, content):
        return None
    return f"Level {level + 1} is waiting: make your level {level} choices first"


def entries_at(content: Content, sheet: dict, level: int) -> tuple[list[dict], dict | None]:
    """The class table's entries at a level, then the subclass's; and the subclass when it comes at this level."""
    klass = klass_of(content, sheet)
    found = list(klass.get("levels", {}).get(str(level), []))
    sub = klass.get("subclass") or {}
    sub_entries = list(sub.get("levels", {}).get(str(level), []))
    arrives = sub if sub_entries and not sheet.get("subclass") else None
    return found + sub_entries, arrives


def level_up(sheet: dict, content: Content) -> dict:
    before_hp = max_hp(sheet, content)
    before_prof = prof_of(int(sheet.get("level", 1)))
    before_slots = spellbook.slots_max(content, sheet)
    level = int(sheet.get("level", 1)) + 1
    sheet["level"] = level
    entries, sub = entries_at(content, sheet, level)
    gains = [f"Level {level}", f"+{max_hp(sheet, content) - before_hp} hit points"]
    gains.append(f"One more Hit Die (d{hit_die(sheet, content)})")
    if prof_of(level) != before_prof:
        gains.append(f"Proficiency Bonus +{prof_of(level)}")
    slots = spellbook.slots_max(content, sheet)
    if slots != before_slots:
        gains.append("Spell slots: " + ", ".join(f"{n} of level {lv}" for lv, n in sorted(slots.items())))
    if sub is not None:
        sheet["subclass"] = sub["id"]
        gains.append(f"Subclass: {sub.get('label', sub['id'])}")
    for entry in entries:
        gains.append(_line(entry))
        if not entry.get("grow") and entry["id"] not in sheet.get("features", []):
            sheet["features"] = [*sheet.get("features", []), entry["id"]]
    chosen = picks.build(sheet, content, entries) + spell_picks.at_level(sheet, content, level)
    sheet["pending"] = {"level": level, "picks": chosen} if chosen else None
    return {"level": level, "gains": gains, "pending": sheet["pending"]}


def _line(entry: dict) -> str:
    if entry.get("grow"):
        return entry.get("text", "")
    return f"New: {entry.get('label', entry['id'])}. {entry.get('text', '')}".strip()
