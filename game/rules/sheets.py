"""A hero's sheet in the game and the numbers it puts on the figure (docs/heroes.md section 1).

    sheet_of(game, content, hero_id) -> dict | None     Game.sheets, else the content's (a game made before them)
    gear_of_sheet(sheet) -> (holds, wears, pack)         where its things are at Begin: the body armour (`armor`)
                                                         is worn, every other carried thing is in the pack
    refresh(game, content, fig)                          the derived numbers onto the figure: max_hp (hp kept
                                                         within it), ac, speed, init, checks, attacks
    fill(game, content)                                  a loaded game: a sheet for every hero that has none (an
                                                         old save), its armour worn, the numbers refreshed
    untrained_armour(game, content, fig) -> bool         the price of armour the hero is not trained in

The attacks on the figure are the weapon attacks of what it holds and can draw (game/rules/weapons.py), then the
spells it can cast (game/rules/spell_entries.py; a content tree without the spell catalogue: the spells its sheet
writes in `attacks`), then the class features it uses from the turn bar (game/rules/feature_use.py), then the Unarmed
Strike. The spells that last on the figure add to its AC, speed and hit points (game/rules/spell_effects.py). Without
the rules data (a made-up content tree) nothing is derived: the sheet's own numbers stand.
"""

import copy

from game.content.model import Content
from game.rules import armour, feature_use, spell_effects, spell_entries
from game.rules import sheet as derive
from game.rules.weapons import UNARMED
from game.state.model import Attack, Figure, Game, Held


def sheet_of(game: Game, content: Content, hero_id: str) -> dict | None:
    found = game.sheets.get(hero_id)
    if found is None:
        found = content.heroes.get(hero_id)
    return found


def _held(entry: dict) -> Held:
    return Held(entry["item"], entry.get("skin"))


def gear_of_sheet(sheet: dict) -> tuple[dict, dict, list]:
    holds = {slot: _held(entry) for slot, entry in (sheet.get("holds") or {}).items()}
    wears = {slot: _held(entry) for slot, entry in (sheet.get("wears") or {}).items()}
    if sheet.get("armor") and "body" not in wears:
        wears["body"] = Held(sheet["armor"])
    placed = [h.item for h in [*holds.values(), *wears.values()]]
    pack = []
    for entry in sheet.get("inventory") or []:
        item_id = entry.get("item") if isinstance(entry, dict) else entry
        count = int(entry.get("count", 1)) if isinstance(entry, dict) else 1
        for _ in range(count):  # "count": several of a thing (8 javelins), one Held each
            if item_id in placed:
                placed.remove(item_id)
            else:
                pack.append(Held(item_id, entry.get("skin") if isinstance(entry, dict) else None))
    return holds, wears, pack


def numbers_of(content: Content, sheet: dict, fig: Figure) -> dict:
    return derive.numbers(sheet, fig.holds, fig.wears, fig.pack, content)


def refresh(game: Game, content: Content, fig: Figure) -> None:
    sheet = sheet_of(game, content, fig.id) if fig.side == "hero" else None
    if sheet is None or not content.rules:
        return
    put_numbers(fig, sheet, numbers_of(content, sheet, fig), content)


def put_numbers(fig: Figure, sheet: dict, found: dict, content: Content | None = None) -> None:
    spell_effects.drop_on_armour(fig, content)
    fig.max_hp = found["max_hp"] + spell_effects.hp_bonus(fig)
    fig.hp = min(fig.hp, fig.max_hp)
    fig.ac = found["ac"] + spell_effects.ac_bonus(fig, sheet, content)
    fig.speed = found["speed"] + spell_effects.speed_bonus(fig)
    fig.init = found["init"]
    fig.checks = dict(found["checks"])
    fig.attacks = attacks_of(sheet, found["attacks"], content)


def attacks_of(sheet: dict, weapons: list[dict], content: Content | None = None) -> list[Attack]:
    blows = [_attack(a) for a in weapons if a["id"] != UNARMED]
    if content is not None and content.rules.get("spells"):
        spells = [_attack(entry) for entry in spell_entries.entries(content, sheet)]
    else:
        spells = [Attack(**_fields(entry)) for entry in sheet.get("attacks") or [] if entry.get("kind") == "spell"]
    used = [_attack(a) for a in feature_use.entries(sheet)]
    strike = [_attack(a) for a in weapons if a["id"] == UNARMED]
    return blows + spells + used + strike


ATTACK_KEYS = ("id", "name", "to_hit", "damage", "reach", "range", "kind", "use", "roll", "uses", "bonus")
ATTACK_KEYS += ("free", "feature", "aim", "spell", "level", "type")


def _fields(entry: dict) -> dict:
    return {key: entry[key] for key in ATTACK_KEYS if key in entry}


def _attack(found: dict) -> Attack:
    return Attack(**_fields(found))


def fill(game: Game, content: Content) -> None:
    for fig in game.heroes():
        if fig.id not in game.sheets and fig.id in content.heroes:
            game.sheets[fig.id] = copy.deepcopy(content.heroes[fig.id])
            _wear_old_armour(fig, game.sheets[fig.id])
        refresh(game, content, fig)


def _wear_old_armour(fig: Figure, sheet: dict) -> None:
    """A save from before the body slot: the sheet's armour was counted in the AC, so it is worn."""
    armor = sheet.get("armor")
    carried = [h.item for h in [*fig.holds.values(), *fig.wears.values(), *fig.pack]]
    if armor and "body" not in fig.wears and armor not in carried:
        fig.wears["body"] = Held(armor)


def untrained_armour(game: Game, content: Content, fig: Figure) -> bool:
    sheet = sheet_of(game, content, fig.id) if fig.side == "hero" else None
    if sheet is None or not content.rules:
        return False
    return armour.untrained(sheet, fig.wears, content)
