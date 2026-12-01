"""The act's level milestones are ones the game can give (docs/heroes.md section 4, game/rules/levels.py).

    problems(content) -> list[str]

Each milestone is {"level": N, "pages": count}, {"level": N, "enter": "<zone of the act>"} or {"level": N, "quest":
"<quest of the act>"} (game/rules/quests.py progress): the levels go 2, 3, 4 in order (one level at a time, 4 at
most), a page count is a whole number from 1 and grows, and the class of every ready hero has its table up to the
top milestone, every pick of a kind the level-up knows. Without the rules data nothing about classes is checked.
"""

from game.content.model import Content
from game.rules.levels import TOP_LEVEL
from game.rules.picks import OPTIONS

PICKS = {"asi", *OPTIONS}


def problems(content: Content) -> list[str]:
    stones = list(content.act.levels)
    out = []
    for n, stone in enumerate(stones):
        out += _stone_problems(content, stone, n + 2)
    pages = [int(s["pages"]) for s in stones if isinstance(s.get("pages"), int)]
    if pages != sorted(pages):
        out.append(f"act {content.act.id}: the level milestones' page counts must grow")
    if content.rules and stones:
        out += _class_problems(content, max(int(s.get("level", 1)) for s in stones if isinstance(s.get("level"), int)))
    return out


def _stone_problems(content: Content, stone: dict, want: int) -> list[str]:
    where = f"act {content.act.id}: level milestone {stone}"
    level = stone.get("level")
    if level != want or want > TOP_LEVEL:
        return [f"{where}: the levels go 2, 3, 4 in order (one at a time, {TOP_LEVEL} at most)"]
    keys = {"pages", "enter", "quest"} & set(stone)
    if len(keys) != 1:
        return [f"{where}: give one of pages, enter or quest"]
    if "pages" in stone and not (isinstance(stone["pages"], int) and stone["pages"] >= 1):
        return [f"{where}: pages is a whole number from 1"]
    zones = {entry["zone"] for entry in content.act.zones}
    if "enter" in stone and stone["enter"] not in zones:
        return [f"{where}: {stone['enter']} is no zone of the act"]
    if "quest" in stone and stone["quest"] not in {q.get("id") for q in content.act.quests}:
        return [f"{where}: {stone['quest']} is no quest of the act"]
    return []


def _class_problems(content: Content, top: int) -> list[str]:
    classes = content.rules.get("classes", {})
    out = []
    for klass in sorted({(content.heroes.get(h) or {}).get("class") for h in content.act.ready_heroes} - {None}):
        table = classes.get(klass, {})
        levels = table.get("levels", {})
        sub = (table.get("subclass") or {}).get("levels", {})
        for level in range(2, top + 1):
            if str(level) not in levels and str(level) not in sub:
                out.append(f"class {klass}: no class table for level {level} (content/rules/classes.json)")
        for entries in [*levels.values(), *sub.values()]:
            for entry in entries:
                kind = (entry.get("pick") or {}).get("id")
                if kind and kind not in PICKS:
                    out.append(f"class {klass}: {entry['id']} has a pick of an unknown kind {kind!r}")
    return out
