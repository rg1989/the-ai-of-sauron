"""The stagehand's walk in a fight (game/rules/fight.py step) with the foes' opportunity attacks as events
(game/rules/opportunity.py): the walk up to the square where a foe strikes (a `walk` cue), that foe's blow as any
blow is told (its roll, its `attack` cue, hit or miss, drops, down: game/table/stage_attack.py), then the rest of
the walk. A hero who drops stops on that square. Each event carries the board of its moment.

    walk(stage, who, goal, dash) -> [the resolve result of each opportunity attack, in order]
"""

from game.rules import fight
from game.table import stage_attack
from game.table.refusal import refuse_if


def walk(stage, who: str, goal, dash: bool) -> list[dict]:
    battle = stage.game.fight
    used = (battle.action_used, battle.bonus_used)
    walked = Walked(stage, who)
    found = fight.step(stage.game, stage.content, who, goal, dash=dash, rng=stage.rng, on_event=walked.keep)
    refuse_if(found)
    dashed = (battle.action_used, battle.bonus_used) != used
    walked.rest(found[0], {"dash": True} if dashed else {})
    return walked.struck


class Walked:
    """The walk's events as they come: a piece of the walk before each strike, the strike, the rest at the end."""

    def __init__(self, stage, who: str):
        self.stage = stage
        self.who = who
        self.at = 0  # the square of the path the last piece ended on
        self.blow: list[tuple] = []  # the events of the strike being made, each with its board
        self.struck: list[dict] = []

    def keep(self, event: tuple) -> None:
        if event[0] == "reach":
            _, index, path = event
            self.piece(path[self.at : index + 1])
            self.at = index
        elif event[0] == "opportunity":
            stage_attack.record_blow(self.stage, event[1], self.blow)
            self.blow = []
            self.struck.append(event[1])
        else:
            self.blow.append((event, self.stage.view(self.stage.game)))

    def piece(self, path, extra=None) -> None:
        if len(path) > 1:
            self.stage.cue("walk", who=self.who, path=[list(c) for c in path], **(extra or {}))

    def rest(self, path, extra: dict) -> None:
        self.piece(path[self.at :], extra)
