"""The stagehand's catch (the DM's catch act): a creature befriended or tricked leaves the story as its act says
(game/rules/defeat.py): the drop cue of each thing it held, then `burst` (caught: its page flies home) or `rested`
(a slay act: laid to rest or tricked; `fade` when its gone words say so: defeat.end_cue). A creature beaten by
damage is the attack's (game/table/stage_attack.py).

    catch(stage, who, how)      Refused when it cannot be caught
"""

from game.rules import defeat
from game.rules.catch import catch as end
from game.table.refusal import refuse_if


def catch(stage, who: str, how: str) -> None:
    fig = stage.figure(who)
    refuse_if(end(stage.game, stage.content, fig.id, on_event=_told(stage, how), how=how))


def _told(stage, how: str):
    def told(event: tuple) -> None:
        if event[0] == "drop":
            stage.cue("drop", who=_dropper(stage, event[1]), item=event[1])
        else:
            own = defeat.own_words(stage.content).get(event[1])
            stage.cue(defeat.end_cue(event[0], own), who=event[1], how=how)

    return told


def _dropper(stage, ground_id: str) -> str | None:
    lying = next((g for g in stage.game.ground if g.id == ground_id), None)
    return next((f.id for f in stage.game.here() if lying and f.cell == lying.cell), None)
