"""The `title` of an entry of a hero's `attacks` (docs/action-panel.md section 5.5): what the tile, its card and the
menus call it. `name` stays what it is (the DM, the rolls and the log use it).

    title(content, attack) -> str

A weapon's is an action by its use, the item's name first: "Quarterstaff Strike", "Dagger Stab", "Longsword Slash",
"Shortsword Stab" (a piercing blade), "Greataxe Chop", "Mace Smash" (a bludgeoning axe-use weapon: the mace, the
flail), "Spear Thrust" (a javelin in melee too), "Shortbow Shot"; a throw is "Throw Dagger"; the off-hand attack is
"Dagger Stab (off hand)"; the Unarmed Strike is "Punch". A spell's is its name in the catalogue ("Fire Bolt"; the
entry's `name` is "fire bolt"); a feature's and a move's is its name, and so is an attack of no catalogue weapon (a
test board's).
"""

from game.content.model import Content
from game.rules.armed import OFFHAND, THROWN, melee_use, weapon_of
from game.rules.spellbook import spell
from game.rules.weapons import UNARMED
from game.state.model import Attack

VERBS = {"staff": "Strike", "dagger": "Stab", "spear": "Thrust", "bow": "Shot"}
BY_TYPE = {  # a use whose verb follows the damage type
    "blade": {"slashing": "Slash", "piercing": "Stab"},
    "axe": {"slashing": "Chop", "bludgeoning": "Smash"},
}
PUNCH = "Punch"


def title(content: Content, attack: Attack) -> str:
    if attack.spell:
        return spell(content, attack.spell).get("name") or attack.name
    if attack.feature or attack.kind in ("spell", "move"):
        return attack.name
    if attack.id == UNARMED:
        return PUNCH
    item_id = weapon_of(attack, content)
    if item_id is None:
        return attack.name
    item = content.items[item_id]
    name = item.get("name", item_id).title()
    if attack.id.endswith(THROWN):
        return f"Throw {name}"
    found = f"{name} {_verb(item)}"
    return f"{found} (off hand)" if attack.id.endswith(OFFHAND) else found


def _verb(item: dict) -> str:
    stats = item.get("stats") or {}
    use = "bow" if stats.get("kind") == "ranged" else melee_use(item, "blade")
    if use in BY_TYPE:
        return BY_TYPE[use].get(stats.get("type", ""), "Strike")
    return VERBS.get(use, "Strike")
