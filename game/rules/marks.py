"""What the basic moves leave on the figures of a fight (SRD 5.2.1), kept in the Fight (game/rules/moves.py sets them).

    of(game, fid) -> ["dodging" | "disengaged" | "hidden" | "helped"]   a figure's marks ([] outside a fight)
    edges(game, me, target) -> (adv, dis, notes)    an attack roll: Dodge, Hidden and Help
    used(game, me, target)                           the attack roll was made: Hidden and the Help on it end
    save_edge(game, fig, ability) -> note | None     Dodge: advantage on Dexterity saves
    reveal(game, fid)                                a hidden figure is hidden no more (it cast a spell, was found)
    turn_begins(game)                                the current figure's turn starts: what it set ends
    lapse(game, who)                                 what `who` set until its next turn ends (also when passed over)

Dodge: until the start of its next turn, attack rolls against it have disadvantage and it has advantage on Dexterity
saves. Disengage: its walk provokes no opportunity attack for the rest of its turn. Hidden: attack rolls against it
have disadvantage; its next attack roll has advantage and ends Hidden. Help: the next attack roll an ally of the
helper makes against that foe has advantage; it ends at the start of the helper's next turn. A figure's reaction
(game/rules/opportunity.py) comes back at the start of its own turn.
"""

from game.rules.board import same_team
from game.state.model import Figure, Game

MARKS = ("dodging", "disengaged", "hidden", "helped")


def of(game: Game, fid: str) -> list[str]:
    fight = game.fight
    if fight is None:
        return []
    found = {
        "dodging": fid in fight.dodging,
        "disengaged": fid in fight.disengaged,
        "hidden": fid in fight.hidden,
        "helped": fid in fight.helped,
    }
    return [mark for mark in MARKS if found[mark]]


def edges(game: Game, me: Figure, target: Figure) -> tuple[bool, bool, list[str]]:
    fight = game.fight
    if fight is None:
        return False, False, []
    adv, dis, notes = False, False, []
    if target.id in fight.dodging:
        dis = True
        notes.append("Dodging: disadvantage")
    if target.id in fight.hidden:
        dis = True
        notes.append("Hidden: disadvantage")
    if me.id in fight.hidden:
        adv = True
        notes.append("Hidden: advantage")
    if _helped(game, me, target):
        adv = True
        notes.append(f"Help: advantage against {target.name}")
    return adv, dis, notes


def _helped(game: Game, me: Figure, target: Figure) -> bool:
    helper = game.figures.get(game.fight.helped.get(target.id, ""))
    return helper is not None and helper.id != me.id and same_team(helper, me)


def used(game: Game, me: Figure, target: Figure) -> None:
    fight = game.fight
    if fight is None:
        return
    if _helped(game, me, target):
        del fight.helped[target.id]
    reveal(game, me.id)


def save_edge(game: Game, fig: Figure, ability: str) -> str | None:
    fight = game.fight
    if fight is None or ability != "dex" or fig.id not in fight.dodging:
        return None
    return "Dodging: advantage"


def reveal(game: Game, fid: str) -> None:
    fight = game.fight
    if fight is not None:
        fight.hidden = [x for x in fight.hidden if x != fid]


def turn_begins(game: Game) -> None:
    fight = game.fight
    fight.disengaged = []
    lapse(game, fight.current)


def lapse(game: Game, who: str) -> None:
    fight = game.fight
    fight.dodging = [x for x in fight.dodging if x != who]
    fight.reacted = [x for x in fight.reacted if x != who]
    for target in [t for t, helper in fight.helped.items() if helper == who]:
        del fight.helped[target]
