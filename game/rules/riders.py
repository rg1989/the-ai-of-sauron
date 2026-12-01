"""What a hero's features add at roll time (SRD 5.2.1), each said in words the roll card can show (`notes`).

    crit_on(game, content, me, attack) -> int        19 with Improved Critical (weapons, Unarmed Strike), else 20
    lucky(game, content, fig) -> bool                 Luck: a 1 on the d20 of a d20 test is rolled again
    edges(game, me, target, attack) -> (adv, dis, notes)   Vex, Sap and Steady Aim
    used_edges(game, me, target)                      the attack roll used them up (and a roll of a jinx)
    inspired(fig, roll, rng) -> note | None           a held Bardic Inspiration die added to a failed attack roll
    inspired_check(fig, out, rng) -> note | None      ... to a failed check or save
    damage(game, content, me, target, attack, roll, rng, adv, dis) -> [note]   on a hit: Savage Attacker, Great
                                                      Weapon Fighting, Sneak Attack, Colossus Slayer
    endure(game, content, fig) -> note | None         Relentless Endurance: a hero at 0 hit points drops to 1 instead

A Bardic Inspiration die is used on the first failed roll it could turn into a success (the board decides for the
player: a die that cannot help is kept). Once-a-turn features are counted in Fight.once.
"""

from game.content.model import Content
from game.rules import features, jinx, marks, opening
from game.rules.armed import weapon_of
from game.rules.board import same_team, standing
from game.rules.dice import roll as roll_dice
from game.rules.grid import adjacent
from game.rules.items import HANDS
from game.rules.weapons import UNARMED
from game.state.model import Attack, Figure, Game


def sheet_of(game: Game, content: Content, fig: Figure) -> dict:
    if fig.side != "hero":
        return {}
    return game.sheets.get(fig.id) or content.heroes.get(fig.id) or {}


def _weapon(content: Content, attack: Attack) -> str | None:
    return weapon_of(attack, content)


def _stats(content: Content, item_id: str | None) -> dict:
    if not item_id:
        return {}
    return (content.items.get(item_id) or {}).get("stats") or {}


def crit_on(game: Game, content: Content, me: Figure, attack: Attack) -> int:
    sheet = sheet_of(game, content, me)
    by_weapon = _weapon(content, attack) is not None or attack.id == UNARMED
    if by_weapon and features.has(sheet, "improved-critical"):
        return 19
    return 20


def lucky(game: Game, content: Content, fig: Figure) -> bool:
    return features.has(sheet_of(game, content, fig), "luck")


def edges(game: Game, me: Figure, target: Figure, attack: Attack) -> tuple[bool, bool, list[str]]:
    fight = game.fight
    if fight is None:
        return False, False, []
    adv, dis, notes = False, False, []
    vexed = fight.vex.get(me.id)
    if vexed and vexed[0] == target.id:
        adv = True
        notes.append(f"Vex: advantage against {target.name}")
    if fight.aimed and fight.current == me.id:
        adv = True
        notes.append("Steady Aim: advantage")
    if me.id in fight.sapped:
        dis = True
        notes.append("Sapped: disadvantage")
    return adv, dis, notes


def used_edges(game: Game, me: Figure, target: Figure) -> None:
    jinx.spend(game, me)  # one of a jinxed hero's rolls at a disadvantage is used (game/rules/jinx.py)
    fight = game.fight
    if fight is None:
        return
    vexed = fight.vex.get(me.id)
    if vexed and vexed[0] == target.id:
        del fight.vex[me.id]
    fight.sapped.pop(me.id, None)
    if fight.current == me.id:
        fight.aimed = False
    marks.used(game, me, target)  # Hidden ends, the Help on the target is used
    opening.used(game, me)  # the opening blow's advantage (game/rules/opening.py) is spent


def inspired(fig: Figure, roll: dict, rng) -> str | None:
    """A missed attack roll the held die could still turn into a hit (never a natural 1)."""
    if not fig.inspired or roll["hit"] or roll["natural"] == 1:
        return None
    if roll["total"] + fig.inspired < roll["target_ac"]:
        return None
    die = roll_dice(f"1d{fig.inspired}", rng)["total"]
    fig.inspired = 0
    roll["total"] += die
    roll["bonus"] += die
    roll["hit"] = roll["total"] >= roll["target_ac"]
    return f"Bardic Inspiration: +{die}"


def inspired_check(fig: Figure, out: dict, rng) -> str | None:
    if not fig.inspired or out["success"] or out["total"] + fig.inspired < out["dc"]:
        return None
    die = roll_dice(f"1d{fig.inspired}", rng)["total"]
    fig.inspired = 0
    out["total"] += die
    out["bonus"] += die
    out["success"] = out["total"] >= out["dc"]
    return f"Bardic Inspiration: +{die}"


def _once(game: Game, fid: str) -> bool:
    """The once-a-turn feature is free this turn; counts it used. Outside a fight it is always free."""
    fight = game.fight
    if fight is None:
        return True
    if fid in fight.once:
        return False
    fight.once.append(fid)
    return True


def damage(game, content, me, target, attack, roll, rng, adv, dis) -> list[str]:
    """Add what the hero's features add to a hit's damage (roll["damage"]), and say each."""
    sheet = sheet_of(game, content, me)
    item = _weapon(content, attack)
    if not sheet or item is None:
        return []
    notes = []
    crit = roll["crit"]
    hurt = roll["damage"]
    great = _great_weapon(sheet, content, me, attack, item)
    if great and any(r < 3 for r in hurt["rolls"]):
        notes.append("Great Weapon Fighting: a 1 or 2 counts as 3")
    hurt = _at_three(hurt) if great else hurt
    if features.has(sheet, "savage-attacker") and _once(game, "savage-attacker"):
        again = roll_dice(attack.damage, rng, crit=crit)
        again = _at_three(again) if great else again
        notes.append(f"Savage Attacker: rolled {hurt['total']} and {again['total']}, kept the higher")
        hurt = max(hurt, again, key=lambda d: d["total"])
    extra = 0
    if _sneaky(game, sheet, content, me, target, attack, item, adv, dis) and _once(game, "sneak-attack"):
        dice = features.at_level(features.entry(content, sheet, "sneak-attack")[0].get("dice", "1d6"), _level(sheet))
        got = roll_dice(dice, rng, crit=crit)["total"]
        extra += got
        notes.append(f"Sneak Attack: +{got} ({dice})")
    if features.has(sheet, "colossus-slayer") and target.hp < target.max_hp and _once(game, "colossus-slayer"):
        got = roll_dice("1d8", rng, crit=crit)["total"]
        extra += got
        notes.append(f"Colossus Slayer: +{got} (1d8)")
    total = max(0, hurt["total"]) + extra
    roll["damage"] = {**hurt, "total": total}
    return notes


def _level(sheet: dict) -> int:
    return int(sheet.get("level", 1))


def _at_three(hurt: dict) -> dict:
    rolls = [max(3, r) for r in hurt["rolls"]]
    return {**hurt, "rolls": rolls, "total": max(0, sum(rolls) + hurt["bonus"])}


def _great_weapon(sheet: dict, content: Content, me: Figure, attack: Attack, item: str) -> bool:
    """Great Weapon Fighting: a melee weapon held in two hands, with the Two-Handed or Versatile property."""
    if "great-weapon-fighting" not in sheet.get("feats", []) or attack.kind != "melee":
        return False
    props = _stats(content, item).get("props", [])
    if "two-handed" in props:
        return True
    hands = [h for h in HANDS if me.holds.get(h) and me.holds[h].item == item]
    return "versatile" in props and len(hands) == 1 and len(me.holds) == 1


def _sneaky(game, sheet, content, me, target, attack, item, adv, dis) -> bool:
    """Sneak Attack: a Finesse or Ranged weapon, and advantage, or an ally of the rogue beside the target (no
    disadvantage). Advantage and disadvantage together cancel: then the ally is what counts."""
    if not features.has(sheet, "sneak-attack"):
        return False
    stats = _stats(content, item)
    if "finesse" not in stats.get("props", []) and stats.get("kind") != "ranged":
        return False
    if adv and dis:
        adv = dis = False  # both cancel: the roll has neither (SRD 5.2.1)
    if adv:
        return True
    if dis:
        return False
    others = (f for f in game.figures.values() if f.zone == me.zone and f.id not in (me.id, target.id))
    return any(standing(f) and same_team(f, me) and adjacent(f.cell, target.cell) for f in others)


def endure(game: Game, content: Content, fig: Figure) -> str | None:
    """Relentless Endurance (orc): at 0 hit points, 1 instead; once a long rest."""
    if fig.hp > 0 or fig.side != "hero" or not features.has(sheet_of(game, content, fig), "relentless-endurance"):
        return None
    sheet = features.own(game, content, fig.id)
    if features.left(content, sheet, "relentless-endurance") == 0:
        return None
    features.spend(sheet, "relentless-endurance")
    fig.hp = 1
    return f"Relentless Endurance: {fig.name} drops to 1 hit point instead"
