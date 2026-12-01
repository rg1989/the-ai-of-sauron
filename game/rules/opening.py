"""The opening blow by the book (docs/sight-and-sneak.md section 3, SRD 5.2.1): an unseen attacker has advantage,
and surprised creatures roll initiative with disadvantage.

    unseen(game, content, me, target, attack) -> bool   asked before a hero's blow opens a fight
    mark(game, me, target)                              the fight just opened: that blow has advantage
    edge(game, me, target) -> bool                      at the roll (game/rules/attack_edges.py)
    used(game, me)                                      the roll is made (game/rules/riders.py used_edges)

A hero's attack with an attack roll, on a figure whose watch (game/rules/watch.py key_of) has not noticed the party,
made from a square where that figure does not notice the hero by the one rule (game/rules/notice_rule.py), as the
hero stands when it strikes, sneaking or not, is unseen. The caller opens the fight with the foes of that watch
surprised (game/rules/fight.py start) and marks the blow. The mark lasts until that roll, or the end of the turn
(game/rules/fight.py begin_turn). A save spell or a spell that always hits gets nothing more.
"""

from game.content.model import Content
from game.rules.board import open_doors, same_team
from game.rules.notice_rule import notices
from game.rules.watch import key_of
from game.state.model import Attack, Figure, Game

UNSEEN = "Unseen: advantage"


def unseen(game: Game, content: Content, me: Figure, target: Figure, attack: Attack | None) -> bool:
    if game.fight is not None or me.side != "hero" or attack is None or attack.roll != "attack":
        return False
    if same_team(me, target) or (key_of(target) or target.id) in game.noticed:
        return False
    zone = content.zones[target.zone]
    return not notices(zone, target, me.cell, open_doors(game), me.sneaking)


def mark(game: Game, me: Figure, target: Figure) -> None:
    game.fight.unseen = {"by": me.id, "target": target.id}


def edge(game: Game, me: Figure, target: Figure) -> bool:
    fight = game.fight
    return fight is not None and fight.unseen == {"by": me.id, "target": target.id}


def used(game: Game, me: Figure) -> None:
    fight = game.fight
    if fight is not None and fight.unseen.get("by") == me.id:
        fight.unseen = {}
