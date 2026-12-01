"""The common moves of a hero's `attacks` in the snapshot (docs/action-panel.md sections 2 and 5.5): Dash,
Disengage, Dodge, Hide, Help and Shove, and a rogue's Cunning Action three, with the same fields as any entry,
`group: "common"`, `kind: "move"`, `title` (its name) and `calm`: whether it works outside a fight (Shove only:
game/table/stage_turn_moves.py). They come after the hero's other entries. Outside a fight they are always sent,
except Hide and the Cunning Action three (Sneak stands there).

    entries(game, content, fig, sheet) -> [entry]
"""

from game.content.model import Content
from game.rules import hide, moves, shove
from game.state.model import Figure, Game

ABOUT = {
    "dash": "You gain extra movement equal to your speed for the rest of this turn.",
    "disengage": "Your movement provokes no opportunity attacks for the rest of this turn.",
    "dodge": (
        "Until the start of your next turn, attack rolls against you have disadvantage and you have advantage on "
        "Dexterity saving throws."
    ),
    "hide": (
        f"Only while no foe can see you: a Dexterity (Stealth) check against DC {hide.DC}. On a success you are "
        "Hidden: attacks against you have disadvantage, and your next attack roll has advantage."
    ),
    "help": (
        "Choose a foe beside you: the next attack roll one of your allies makes against it has advantage, until the "
        "start of your next turn."
    ),
    "shove": (
        "A foe beside you makes a Strength or Dexterity saving throw (its better one); on a failure it is pushed "
        "1 square straight away from you, if that square is free."
    ),
}
CUNNING = "Cunning Action, as a bonus action: "
NOT_CALM = ("hide",)  # not sent outside a fight, nor are the Cunning Action moves


def entries(game: Game, content: Content, fig: Figure, sheet: dict) -> list[dict]:
    offered = moves.offered(sheet)
    if game.fight is None:
        offered = [move for move in offered if not move.bonus and move.does not in NOT_CALM]
    return [_entry(game, content, fig, move) for move in offered]


def _entry(game: Game, content: Content, fig: Figure, move: moves.Move) -> dict:
    made = moves.made(move)
    about = ABOUT[move.does]
    save, math = None, {}
    if move.does == "shove":
        parts = shove.parts(game, content, fig)
        save = {"ability": "str", "or": "dex", "dc": sum(n for _, n in parts)}
        math = {"dc": parts}
    return {
        "cost": "bonus" if move.bonus else "action",
        "group": "common",
        "level": 0,
        "aim": move.aim,
        "id": move.id,
        "name": move.name,
        "title": move.name,
        "calm": move.id in moves.CALM,
        "kind": "move",
        "roll": "move",
        "use": made.use,
        "reach": made.reach,
        "range": 0,
        "uses": 0,
        "left": None,
        "bonus": move.bonus,
        "to_hit": None,
        "damage": "",
        "type": "",
        "save": save,
        "math": math,
        "about": CUNNING + about[0].lower() + about[1:] if move.bonus else about,
    }
