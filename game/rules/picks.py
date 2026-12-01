"""The choices a level-up gives (docs/heroes.md section 2 `pending`), and the answers to them.

    build(sheet, content, entries) -> [pick]     the picks of a level's class-table entries (each entry's `pick`)
    answer(sheet, content, answers) -> str | None  the hero's answers to its pending picks, all at once: applied to
                                                 the sheet and `pending` cleared; or why not, nothing changed

A pick in the data is {"id": "asi", "points": 2} (the Ability Score Improvement: one score +2 or two +1, 20 at
most), or {"id": kind, "count": N, "from": ...} of a kind: "expertise" (skills the hero is trained in, `from` a list
of skills or "trained"), "skills" (skills it is not trained in), "style" (a Fighting Style feat it lacks: the
class's choices) or "mastery" (one more weapon whose mastery it uses, of the kinds its class's Weapon Mastery
allows), or a spell pick (game/rules/spell_picks.py: "cantrips", "book", "savant", "prepared"). An answer is
{"asi": {"str": 2}} or {"<id>": ["option", ...]} with exactly `count` different options.
"""

from game.content.model import Content
from game.rules import spell_picks, weapons
from game.rules.checks import ABILITIES, SKILLS
from game.rules.sheet import ABILITY_NAMES, skill_name

TOP = 20  # an ability score's most from a level-up


def build(sheet: dict, content: Content, entries: list[dict]) -> list[dict]:
    out = []
    for entry in entries:
        rule = entry.get("pick")
        made = _make(sheet, content, entry, rule) if rule else None
        if made is not None:
            out.append(made)
    return out


def _make(sheet: dict, content: Content, entry: dict, rule: dict) -> dict | None:
    label = entry.get("label") or entry.get("text", "").split(":")[0]
    if rule["id"] == "asi":
        return _asi(sheet, label, entry.get("text", ""), int(rule.get("points", 2)))
    options = OPTIONS[rule["id"]](sheet, content, rule)
    if not options:
        return None
    count = min(int(rule.get("count", 1)), len(options))
    return {"id": rule["id"], "label": label, "text": entry.get("text", ""), "count": count, "options": options}


def _asi(sheet: dict, label: str, text: str, points: int) -> dict:
    options = []
    for ability in ABILITIES:
        score = int(sheet["abilities"][ability])
        if score < TOP:
            most = min(points, TOP - score)
            options.append({"id": ability, "name": ABILITY_NAMES[ability], "text": str(score), "most": most})
    return {"id": "asi", "label": label, "text": text, "points": points, "options": options}


def _skill(skill: str) -> dict:
    return {"id": skill, "name": skill_name(skill), "text": ABILITY_NAMES[SKILLS[skill]]}


def _expertise(sheet: dict, content: Content, rule: dict) -> list[dict]:
    allowed = rule.get("from")
    trained = [s for s in SKILLS if s in sheet.get("skills", []) and s not in sheet.get("expertise", [])]
    if isinstance(allowed, list):
        trained = [s for s in trained if s in allowed]
    return [_skill(s) for s in trained]


def _skills(sheet: dict, content: Content, rule: dict) -> list[dict]:
    return [_skill(s) for s in SKILLS if s not in sheet.get("skills", [])]


def _styles(sheet: dict, content: Content, rule: dict) -> list[dict]:
    klass = content.rules.get("classes", {}).get(sheet.get("class"), {})
    feats = content.rules.get("feats", {})
    had = set(sheet.get("feats", []))
    styles = (klass.get("choices") or {}).get("style", [])
    return [
        {"id": s, "name": feats[s]["label"], "text": feats[s]["text"]} for s in styles if s in feats and s not in had
    ]


def _masteries(sheet: dict, content: Content, rule: dict) -> list[dict]:
    klass = content.rules.get("classes", {}).get(sheet.get("class"), {})
    kind = (klass.get("mastery") or {}).get("from", "any")
    had = set(weapons.masteries(sheet, content))
    labels = content.rules.get("combat", {}).get("masteries", {})
    out = []
    for item_id, item in content.items.items():
        stats = item.get("stats") or {}
        if not weapons.is_weapon(content, item_id) or item_id in had or not stats.get("mastery"):
            continue
        if kind == "melee" and stats.get("kind") != "melee":
            continue
        if kind == "trained" and not weapons.trained(sheet, content, item_id):
            continue
        mastery = labels.get(stats["mastery"], {})
        label = mastery.get("label", "")
        if stats["mastery"] not in weapons.MASTERIES_IN_PLAY:
            label += " (not in play yet)"
        out.append({"id": item_id, "name": item.get("name", item_id), "text": f"{label}: {mastery.get('text', '')}"})
    return out


OPTIONS = {"expertise": _expertise, "skills": _skills, "style": _styles, "mastery": _masteries}
OPTIONS |= spell_picks.OPTIONS


# --- answers ----------------------------------------------------------------------------------------------------


def answer(sheet: dict, content: Content, answers) -> str | None:
    pending = sheet.get("pending")
    if not pending:
        return "No level-up waits for a choice."
    if not isinstance(answers, dict):
        return "Answer each choice of the level-up."
    picks = pending.get("picks", [])
    unknown = [key for key in answers if key not in {p["id"] for p in picks}]
    if unknown:
        return "That is not a choice of this level-up."
    for pick in picks:
        why = _check(pick, answers.get(pick["id"]))
        if why:
            return why
    why = spell_picks.cross_check(sheet, content, picks, answers)
    if why:
        return why
    for pick in picks:
        _apply(sheet, content, pick, answers[pick["id"]])
    sheet["pending"] = None
    return None


def _check(pick: dict, given) -> str | None:
    if given is None:
        return f"Choose the {pick['label']} first."
    if pick["id"] == "asi":
        return _check_points(pick, given)
    names = {o["id"]: o["name"] for o in pick["options"]}
    if not isinstance(given, list) or len(set(map(str, given))) != len(given) or len(given) != pick["count"]:
        return f"{pick['label']}: choose {pick['count']} different {'option' if pick['count'] == 1 else 'options'}."
    wrong = [str(g) for g in given if str(g) not in names]
    if wrong:
        return f"{pick['label']}: {wrong[0].replace('-', ' ')} is not one of the choices."
    return None


def _check_points(pick: dict, given) -> str | None:
    most = {o["id"]: o["most"] for o in pick["options"]}
    if not isinstance(given, dict) or not given:
        return f"{pick['label']}: give {pick['points']} points to the abilities."
    for ability, n in given.items():
        if ability not in most:
            return f"{pick['label']}: {ABILITY_NAMES.get(ability, 'that')} cannot be raised."
        if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= most[ability]:
            return f"{pick['label']}: {ABILITY_NAMES.get(ability, ability)} can go up by {most[ability]} at most."
    if sum(given.values()) != pick["points"]:
        return f"{pick['label']}: give exactly {pick['points']} points."
    return None


def _apply(sheet: dict, content: Content, pick: dict, given) -> None:
    kind = pick["id"]
    if kind == "asi":
        for ability, n in given.items():
            sheet["abilities"][ability] = int(sheet["abilities"][ability]) + int(n)
    elif kind == "expertise":
        sheet["expertise"] = [*sheet.get("expertise", []), *given]
    elif kind == "skills":
        sheet["skills"] = [*sheet.get("skills", []), *given]
    elif kind == "style":
        sheet["feats"] = [*sheet.get("feats", []), *given]
    elif kind == "mastery":
        sheet["mastery"] = [*weapons.masteries(sheet, content), *given]
    elif kind in spell_picks.OPTIONS:
        spell_picks.apply(sheet, kind, given)
