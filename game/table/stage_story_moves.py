"""The stagehand's story moves (game/rules/story_moves.py): a person of the act goes where the story sends them once
a quest is done. Seen by a hero, the figure walks out through the nearest way out of its zone, shown as a flee is
(the `flee` cue: it runs its path and dives into the way out); unseen, or with no way out it can reach, it goes at
once. Either way one quiet `story_move` beat names who went where, and the BOARD's "not here any more" part tells
the DM where they went (game/dm/board_gone.py).

    run(stage) -> [facts]       every move due now (game/table/jobs.py settle), with one fact each for the DM
"""

from game.rules import sight, story_moves
from game.rules.grid import cell_name
from game.rules.walk import move_along


def run(stage) -> list[str]:
    facts = []
    for who, key, move in story_moves.due(stage.game, stage.content):
        stage.game.moved.append(key)
        fig = stage.game.figures.get(who)
        if not story_moves.movable(fig, move):
            continue
        fact = _move(stage, fig, move)
        if fact:
            facts.append(fact)
    return facts


def _move(stage, fig, move: dict) -> str | None:
    game, content = stage.game, stage.content
    seen = fig.zone == game.zone and fig.id in sight.in_sight(game, content)
    walked = story_moves.way_out(game, content, fig, move["zone"]) if seen else None
    if walked:
        path, exit_cell = walked
        move_along(game, content.zones[fig.zone], fig, path)
    if story_moves.arrive(game, content, fig, move) is None:
        if walked:  # nowhere free over there: it only walked
            stage.cue("walk", who=fig.id, path=[list(c) for c in path])
        return None
    if walked:
        stage.cue("flee", who=fig.id, path=[list(c) for c in path], exit=list(exit_cell))
    stage.record("state", what="story_move", who=fig.id, zone=fig.zone, cell=cell_name(fig.cell))
    zone = content.zones[fig.zone]
    return f"{fig.name} went to {zone.name}."
