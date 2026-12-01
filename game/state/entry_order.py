"""The order of a hero's weapon entries in the snapshot, the same whatever is in its hands (the critic on two
screens: the attack tiles changed places after every weapon change). Only the snapshot's view is ordered; the rules
keep their own list (the default blow is the server's choice from it, game/rules/attack.py).

in_kit_order(attacks, content, hero_id) -> the same attacks, the weapon entries in the places weapon entries had,
ordered by the hero's starting kit (content/heroes/<id>.json: what it holds, then its inventory), a weapon not in
that kit after those by item id; for one weapon its melee entry, then its thrown entry, then its off-hand entry; the
Punch (an attack made with no item) last. Spells, features and claws keep their places.
"""

from game.content.model import Content
from game.rules.armed import OFFHAND, THROWN, weapon_of
from game.state.model import Attack

LAST = (2, "", 0)  # a weapon attack with no item: the Punch


def _kit(content: Content, hero_id: str) -> list[str]:
    """The item ids of the hero's starting kit, in its file's order, each once."""
    hero = content.heroes.get(hero_id) or {}
    held = [entry.get("item") for entry in (hero.get("holds") or {}).values()]
    pack = [entry.get("item") for entry in hero.get("inventory") or []]
    return list(dict.fromkeys(item for item in [*held, *pack] if item))


def _variant(attack: Attack) -> int:
    if attack.id.endswith(OFFHAND):
        return 2
    return 1 if attack.id.endswith(THROWN) else 0


def _key(attack: Attack, content: Content, kit: list[str]) -> tuple:
    item = weapon_of(attack, content)
    if item is None:
        return LAST
    if item in kit:
        return (0, f"{kit.index(item):04d}", _variant(attack))
    return (1, item, _variant(attack))


def _is_weapon_entry(attack: Attack) -> bool:
    return attack.kind != "spell" and not attack.feature


def in_kit_order(attacks: list[Attack], content: Content, hero_id: str) -> list[Attack]:
    kit = _kit(content, hero_id)
    weapons = iter(sorted((a for a in attacks if _is_weapon_entry(a)), key=lambda a: _key(a, content, kit)))
    return [next(weapons) if _is_weapon_entry(a) else a for a in attacks]
