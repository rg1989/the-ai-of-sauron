"""Shove (SRD 5.2.1, a use of the Unarmed Strike): a foe within 1 square, no bigger than Large, makes a Strength or
Dexterity saving throw (its better one) against DC 8 + the hero's Strength modifier + its proficiency bonus; on a
failure it is pushed 1 square straight away from the hero when that square is free. Prone is not in the game yet:
a shove only pushes.

    dc(game, content, me) -> int
    parts(game, content, me) -> [[label, number]]       the DC's parts, in the order the book adds them
    save(game, content, me, target, rng) -> the target's save (game/rules/saves.py)
    push(game, content, me, target) -> [from, to] | None      a failed save: one square away, when it is free
"""

from game.content.model import Content
from game.rules import saves
from game.rules.board import end_test
from game.rules.sheet import mod, prof_of
from game.state.model import Figure, Game

TOO_BIG = ("huge", "gargantuan")
NAMES = {"str": "Strength", "dex": "Dexterity"}


def _sheet(game: Game, content: Content, me: Figure) -> dict:
    return game.sheets.get(me.id) or content.heroes.get(me.id) or {}


def parts(game: Game, content: Content, me: Figure) -> list[list]:
    sheet = _sheet(game, content, me)
    strength = mod(sheet.get("abilities", {}).get("str", 10))
    prof = prof_of(int(sheet.get("level", 1)))
    return [["Base", 8], ["Strength", strength], ["Proficiency", prof]]


def dc(game: Game, content: Content, me: Figure) -> int:
    return sum(n for _, n in parts(game, content, me))


def too_big(content: Content, target: Figure) -> bool:
    size = (content.kinds.get(target.kind) or {}).get("size", "medium")
    return size in TOO_BIG


def ability_of(game: Game, content: Content, target: Figure) -> str:
    """The save the target makes: its better of Strength and Dexterity (Strength on a tie)."""
    strength = saves.bonus(game, content, target, "str")
    dex = saves.bonus(game, content, target, "dex")
    return "dex" if dex > strength else "str"


def save(game: Game, content: Content, me: Figure, target: Figure, rng=None) -> dict:
    ability = ability_of(game, content, target)
    return saves.save(game, content, target, ability, dc(game, content, me), rng, magic=False)


def _sign(n: int) -> int:
    return (n > 0) - (n < 0)


def push(game: Game, content: Content, me: Figure, target: Figure) -> list | None:
    zone = content.zones[target.zone]
    step = (target.cell[0] + _sign(target.cell[0] - me.cell[0]), target.cell[1] + _sign(target.cell[1] - me.cell[1]))
    if not end_test(game, zone, target.id)(step):
        return None
    path = [target.cell, step]
    target.cell = step
    return path
