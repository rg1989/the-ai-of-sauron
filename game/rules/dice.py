"""Dice: an expression roll, the d20 with advantage, a check against a DC and an attack roll against an AC.

Ported from the old dm/rules/rules.py. Every number in the game comes from here, never from the DM. Each function
takes an injectable `rng` (anything with `randint`); the default is the system's crypto random, so the dice cannot
be steered. Advantage and disadvantage are two booleans: both together give a plain roll (SRD 5.2.1).
"""

import re
import secrets

RNG = secrets.SystemRandom()

_DICE = re.compile(r"^\s*(\d*)\s*d\s*(\d+)\s*(?:([+-])\s*(\d+))?\s*$", re.I)
_FLAT = re.compile(r"\s*[+-]?\d+\s*")


def roll(expr: str, rng=None, crit: bool = False) -> dict:
    """Roll one term: "2d6+3", "1d4-1", "d8" or a flat "5". A crit rolls the dice twice, the bonus once.
    Returns {"expr", "rolls", "bonus", "total"}; the total is never below zero."""
    rng = rng or RNG
    expr = str(expr).strip()
    if _FLAT.fullmatch(expr):
        n = int(expr)
        return {"expr": expr, "rolls": [], "bonus": n, "total": n}
    found = _DICE.match(expr)
    if not found:
        raise ValueError(f"bad dice expression: {expr!r}")
    count, sides = int(found.group(1) or 1), int(found.group(2))
    if not (1 <= count <= 50 and 2 <= sides <= 1000):
        raise ValueError(f"dice out of range: {expr!r}")
    bonus = int(found.group(4) or 0)
    if found.group(3) == "-":
        bonus = -bonus
    rolls = [rng.randint(1, sides) for _ in range(count * (2 if crit else 1))]
    return {"expr": expr, "rolls": rolls, "bonus": bonus, "total": max(0, sum(rolls) + bonus)}


def d20(rng=None, adv: bool = False, dis: bool = False, lucky: bool = False) -> tuple[int, list[int]]:
    """(the die kept, every die rolled). Advantage keeps the higher of two, disadvantage the lower; both: one die.
    `lucky` (a halfling's Luck): a die that shows 1 is rolled again, and the new roll is used."""
    kept, rolls, _ = d20_lucky(rng, adv, dis, lucky)
    return kept, rolls


def d20_lucky(rng=None, adv: bool = False, dis: bool = False, lucky: bool = False) -> tuple[int, list[int], bool]:
    """d20 and whether Luck rolled a 1 again."""
    rng = rng or RNG
    if adv and dis:
        adv = dis = False
    rolls = [rng.randint(1, 20) for _ in range(2 if adv or dis else 1)]
    again = lucky and 1 in rolls
    if lucky:
        rolls = [rng.randint(1, 20) if r == 1 else r for r in rolls]
    kept = min(rolls) if dis else max(rolls)
    return kept, rolls, again


def check(bonus: int, dc: int, rng=None, adv: bool = False, dis: bool = False, lucky: bool = False) -> dict:
    """A d20 test: d20 + bonus against a DC. No natural 20 or 1 rule (checks and saves)."""
    natural, rolls = d20(rng, adv, dis, lucky)
    total = natural + int(bonus)
    return {
        "rolls": rolls,
        "natural": natural,
        "bonus": int(bonus),
        "total": total,
        "dc": int(dc),
        "adv": bool(adv),
        "dis": bool(dis),
        "success": total >= int(dc),
    }


def attack_roll(
    to_hit: int,
    damage: str,
    target_ac: int,
    rng=None,
    adv: bool = False,
    dis: bool = False,
    crit_on: int = 20,
    lucky: bool = False,
) -> dict:
    """An attack: d20 + to_hit against the AC. A natural 20 (or crit_on and up) always hits and crits, doubling the
    damage dice; a natural 1 always misses. "damage" is the roll() of the damage (0 at the least: SRD 5.2.1, a
    penalty may bring it to 0, never below), or None on a miss."""
    rng = rng or RNG
    natural, rolls = d20(rng, adv, dis, lucky)
    total = natural + int(to_hit)
    crit = natural >= int(crit_on) and natural != 1
    hit = crit or (natural != 1 and total >= int(target_ac))
    return {
        "rolls": rolls,
        "natural": natural,
        "bonus": int(to_hit),
        "total": total,
        "target_ac": int(target_ac),
        "adv": bool(adv),
        "dis": bool(dis),
        "hit": hit,
        "crit": crit,
        "damage": roll(damage, rng, crit=crit) if hit else None,
    }
