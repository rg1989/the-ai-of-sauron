"""Weapon masteries on the board (SRD 5.2.1): Graze, Vex, Sap, Slow and Push work here, Nick in
game/rules/turn_cost.py; Topple and Cleave are not in play yet (no prone, no second target).

    mastery_of(game, content, me, attack) -> str | None    the mastery this attack uses: a hero with Weapon
                                                           Mastery attacking with a weapon it picked
    graze(game, content, me, attack) -> int                on a miss: the ability modifier the roll used (0: none)
    on_hit(game, content, me, target, attack, damage) -> (notes, push path or None)
    turn_begins(game)                                      the current figure's turn starts: what it set lapses
    lapse(game, setter)                                    what `setter` set ends (its turn, or its passed-over one)
                                                           (Sap, Slow), and Slow takes 2 squares of its movement
    turn_ends(game)                                        the current figure's turn ends: its Vex lasts one turn more

Vex: after a hit that deals damage, advantage on the attacker's next attack roll against that creature before the
end of its next turn. Sap: after a hit, the target has disadvantage on its next attack roll before the start of the
attacker's next turn. Slow: after a hit that deals damage, the target's speed is 10 ft (2 squares) less until the
start of the attacker's next turn (it does not add up). Push: after a hit, a Large or smaller creature is pushed up
to 10 ft (2 squares) straight away from the attacker, stopping at anything in the way.
"""

from game.content.model import Content
from game.rules import features, weapons
from game.rules.armed import weapon_of
from game.rules.board import end_test
from game.state.model import Attack, Figure, Game

IN_PLAY = weapons.MASTERIES_IN_PLAY
SLOW = 2  # squares
PUSH = 2  # squares
TOO_BIG = ("huge", "gargantuan")


def _sheet(game: Game, content: Content, me: Figure) -> dict:
    if me.side != "hero":
        return {}
    return game.sheets.get(me.id) or content.heroes.get(me.id) or {}


def mastery_of(game: Game, content: Content, me: Figure, attack: Attack) -> str | None:
    sheet = _sheet(game, content, me)
    item = weapon_of(attack, content)
    if not sheet or item is None or not features.has(sheet, "weapon-mastery"):
        return None
    if item not in weapons.masteries(sheet, content):
        return None
    mastery = ((content.items.get(item) or {}).get("stats") or {}).get("mastery")
    return mastery if mastery in IN_PLAY else None


def graze(game: Game, content: Content, me: Figure, attack: Attack) -> int:
    if mastery_of(game, content, me, attack) != "graze":
        return 0
    item = weapon_of(attack, content)
    return max(0, weapons.ability_mod(_sheet(game, content, me), content, item))


def on_hit(game: Game, content: Content, me: Figure, target: Figure, attack: Attack, damage: int):
    mastery = mastery_of(game, content, me, attack)
    fight = game.fight
    if mastery is None or fight is None or target.status != "here" or target.down:
        return [], None
    if mastery == "vex" and damage > 0:
        fight.vex[me.id] = [target.id, True]
        return [f"Vex: advantage on {me.name}'s next attack against {target.name}"], None
    if mastery == "sap":
        fight.sapped[target.id] = me.id
        return [f"Sap: {target.name} has disadvantage on its next attack"], None
    if mastery == "slow" and damage > 0:
        fight.slowed[target.id] = me.id
        return [f"Slow: {target.name} moves 2 squares less"], None
    if mastery == "push":
        path = _push(game, content, me, target)
        return ([f"Push: {target.name} is pushed back"], path) if path else ([], None)
    return [], None


def _sign(n: int) -> int:
    return (n > 0) - (n < 0)


def _push(game: Game, content: Content, me: Figure, target: Figure) -> list | None:
    size = (content.kinds.get(target.kind) or {}).get("size", "medium")
    if size in TOO_BIG:
        return None
    zone = content.zones[target.zone]
    dx, dy = _sign(target.cell[0] - me.cell[0]), _sign(target.cell[1] - me.cell[1])
    ok = end_test(game, zone, target.id)
    path = [target.cell]
    for _ in range(PUSH):
        nxt = (path[-1][0] + dx, path[-1][1] + dy)
        if not ok(nxt):
            break
        path.append(nxt)
    if len(path) < 2:
        return None
    target.cell = path[-1]
    return path


def speed_of(game: Game, fig: Figure) -> int:
    """`fig`'s speed now, less the 2 squares each Slow mastery and Ray of Frost take while active."""
    fight = game.fight
    if fight is None:
        return fig.speed
    drop = sum(SLOW for book in (fight.slowed, fight.frosted) if fig.id in book)
    return max(0, fig.speed - drop)


def turn_begins(game: Game) -> None:
    fight = game.fight
    now = fight.current
    lapse(game, now)
    fight.move_left = speed_of(game, game.figures[now])


def lapse(game: Game, setter: str) -> None:
    """What `setter` set until the start of its next turn ends (also when its turn is passed over: down or gone)."""
    fight = game.fight
    for book in (fight.sapped, fight.slowed, fight.frosted):
        for target in [t for t, by in book.items() if by == setter]:
            del book[target]


def turn_ends(game: Game) -> None:
    fight = game.fight
    vexed = fight.vex.get(fight.current)
    if vexed is None:
        return
    if vexed[1]:
        vexed[1] = False
    else:
        del fight.vex[fight.current]
