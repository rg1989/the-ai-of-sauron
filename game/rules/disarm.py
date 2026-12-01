"""A creature that lets go of its weapon strikes bare-handed (churchyard play1: Bartos's greataxe fell on the first
hit and he kept its +3, 1d10+2). A creature's weapon attack is named by the item it swings ("greataxe"), as a
hero's is (game/rules/weapons.py); once that item leaves its hand, the attack becomes the SRD 5.2.1 Unarmed Strike:
the same attack bonus, 1 + its damage bonus (the Strength modifier the weapon added) bludgeoning. Heroes are not
touched: their attacks follow what they hold (game/rules/sheets.py). A creature's own attacks (claws, bite) stay.

    bare_handed(fig, item_id)       after `fig` let go of `item_id` (game/rules/items.py drop)
    unarmed_of(attack) -> Attack    the unarmed strike in place of a weapon attack
"""

import re
from dataclasses import replace

from game.state.model import Attack, Figure

UNARMED = "unarmed-strike"
WEAPON_KINDS = ("melee", "ranged")
BONUS = re.compile(r"([+-]\d+)\s*$")


def bare_handed(fig: Figure, item_id: str) -> None:
    if fig.side == "hero" or any(h.item == item_id for h in fig.holds.values()):
        return
    fig.attacks = [unarmed_of(a) if a.id == item_id and a.kind in WEAPON_KINDS else a for a in fig.attacks]


def unarmed_of(attack: Attack) -> Attack:
    found = BONUS.search(attack.damage or "")
    bonus = int(found.group(1)) if found else 0
    return replace(
        attack,
        id=UNARMED,
        name="unarmed strike",
        damage=str(max(1, 1 + bonus)),
        type="bludgeoning",
        kind="melee",
        use="unarmed",
        reach=1,
        range=0,
    )
