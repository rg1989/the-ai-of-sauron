"""Damage types against a figure, by the SRD 5.2.1: Immunity, the damage "doesn't affect you in any way";
Resistance, the damage is halved (rounded down).

    defences(game, content, fig) -> (immune types, resisted types)
    taken(game, content, fig, damage, dtype) -> (damage taken, note | None)

A creature's are its kind's `immune` and `resist` (content/catalog/kinds.json, from its stat block); a hero's are
its species' `resist` and its species picks' (a dwarf: poison; a tiefling's legacy; a dragonborn's ancestry).
"""

from game.content.model import Content
from game.rules.sheet import species_of
from game.state.model import Figure, Game


def _species_resist(sheet: dict, content: Content) -> list[str]:
    species = species_of(sheet, content)
    found = list(species.get("resist", []))
    picks = sheet.get("picks") or {}
    for key, pick in species.get("picks", {}).items():
        option = pick.get("options", {}).get(picks.get(key, pick.get("default")), {})
        found += option.get("resist", [])
    return found


def defences(game: Game, content: Content, fig: Figure) -> tuple[list[str], list[str]]:
    if fig.side == "hero":
        sheet = game.sheets.get(fig.id) or content.heroes.get(fig.id) or {}
        return [], _species_resist(sheet, content) if content.rules else []
    kind = content.kinds.get(fig.kind) or {}
    return list(kind.get("immune", [])), list(kind.get("resist", []))


def taken(game: Game, content: Content, fig: Figure, damage: int, dtype: str) -> tuple[int, str | None]:
    if damage <= 0 or not dtype:
        return max(0, damage), None
    immune, resisted = defences(game, content, fig)
    if dtype in immune:
        return 0, f"{dtype.title()}: {fig.name} is immune"
    if dtype in resisted:
        return damage // 2, f"{dtype.title()}: {fig.name} resists ({damage // 2} damage, not {damage})"
    return damage, None
