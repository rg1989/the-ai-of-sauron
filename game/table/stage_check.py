"""The stagehand's check: a hero's ability check, skill check or saving throw against a DC, as a roll event.

    check(stage, who, stat, dc, why="") -> the RESULT text for the DM ("Nina persuasion 15 vs DC 12: success.")
    rolled(stage, who, stat, dc, why="") -> (success, the RESULT text)     the same check (a steal reads its success)

Armour the hero is not trained in gives disadvantage on a Strength or Dexterity test (SRD 5.2.1, Armor Training);
armour with "Stealth: disadvantage" (chain mail) gives it on Dexterity (Stealth) checks.
A gnome's Gnomish Cunning gives advantage on Intelligence, Wisdom and Charisma saves; a halfling's Luck rerolls a 1; a
held Bardic Inspiration die is added to a failure it can mend (game/rules/riders.py), said in the roll's `notes`.
A convincing argument by the hero who spoke gives advantage on persuasion, deception and intimidation
(game/table/persuasion.py, docs/decisions.md section 6). A jinxed hero (game/rules/jinx.py) rolls at a disadvantage.
"""

from game.rules import armour, checks, features, jinx, riders, saves
from game.rules.sheets import untrained_armour
from game.table import persuasion
from game.table.refusal import Refused

BODY = ("str", "dex")
MINDS = ("int save", "wis save", "cha save")


def _cunning(stage, fig, key: str) -> bool:
    """Gnomish Cunning: advantage on Intelligence, Wisdom and Charisma saving throws."""
    return key in MINDS and features.has(riders.sheet_of(stage.game, stage.content, fig), "gnomish-cunning")


def check(stage, who: str, stat: str, dc: int, why: str = "") -> str:
    return rolled(stage, who, stat, dc, why)[1]


def rolled(stage, who: str, stat: str, dc: int, why: str = "") -> tuple[bool, str]:
    fig = stage.figure(who)
    try:
        key = checks.stat_key(stat)
    except ValueError:
        raise Refused(f"'{stat}' is not a skill, an ability or a save.") from None
    if key.endswith(" save"):
        out = saves.save(stage.game, stage.content, fig, checks.ability_of(key), int(dc), stage.rng, magic=False)
        notes = list(out["notes"])
        what, words = "save", key
    else:
        out, notes = _skill_or_ability(stage, fig, stat, key, int(dc), why)
        what, words = out["kind"], out["stat"].replace("_", " ")
    label = f"{fig.name}: {words}" + (f" ({why})" if why else "")
    ok = "success" if out["success"] else "failure"
    roll = {
        "who": who,
        "what": what,
        "label": label,
        "dice": out["rolls"],
        "bonus": out["bonus"],
        "total": out["total"],
        "against": f"DC {out['dc']}",
        "ok": out["success"],
        "crit": False,
        "damage": None,
    }
    if notes:
        roll["notes"] = notes
    stage.record("roll", False, **roll)
    return out["success"], f"{fig.name} {words} {out['total']} vs DC {out['dc']}: {ok}."


def _skill_or_ability(stage, fig, stat: str, key: str, dc: int, why: str) -> tuple[dict, list[str]]:
    dis = untrained_armour(stage.game, stage.content, fig) and checks.ability_of(key) in BODY
    notes = []
    heavy = armour.stealth_note(fig.wears, stage.content) if key == "stealth" else None
    if heavy:
        dis = True
        notes.append(heavy)
    adv = _cunning(stage, fig, key)
    if adv:
        notes.append("Gnomish Cunning: advantage")
    if persuasion.convincing(stage, fig, key, why):
        adv = True
        notes.append(persuasion.NOTE)
    jinxed = jinx.edge(stage.game, fig)  # a mishap of the DM's patience
    if jinxed:
        dis = True
        notes.append(jinxed)
    lucky = riders.lucky(stage.game, stage.content, fig)
    out = checks.check(fig, stat, dc, stage.rng, adv=adv, dis=dis, lucky=lucky)
    jinx.spend(stage.game, fig)
    mended = riders.inspired_check(fig, out, stage.rng)
    if mended:
        notes.append(mended)
    return out, notes
