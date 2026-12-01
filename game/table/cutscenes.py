"""A cutscene played on the board (docs/integration.md section 4, play_cutscene; docs/SPEC.md section 7).

    play(work, scene)

The `cutscene on` beat (title, backdrop: the screens show the title card), the `stage` figures walk to their cells
together (one beat), every speaker the party does not see walks into sight, the fixed `lines` are spoken (voiced),
the DM plays the scene's `beat` (it is told the lines word for word so it does not repeat them), the `after` figures
walk away together, `cutscene off`, and the scene is in `game.played`. A walk the board cannot make (nobody can reach
that square) is logged and skipped: the figure still stands in the zone.
"""

import logging

from game.table.refusal import Refused
from game.table.telling import NO_ACTIONS
from game.voice import tags

log = logging.getLogger("game.table.cutscenes")

WALK_REACH = 120  # squares a cutscene walk may cover (a figure crossing the zone to meet the party)


def play(work, scene) -> None:
    stage = work.stage
    work.busy("cutscene")
    stage.cutscene(True, scene)
    work.publish()
    _walks(work, [(step["who"], step["cell"]) for step in scene.stage])
    stage.into_sight([line["by"] for line in scene.lines if line["by"] != "narrator"], WALK_REACH)
    work.publish()
    for line in scene.lines:
        _line(work, line)
    work.publish()
    if scene.beat:
        work.tell(beat_ask(work.game, scene))
    _walks(work, [(step["who"], step["walk"]) for step in scene.after])
    stage.cutscene(False, scene)
    work.publish()


def _walks(work, steps: list[tuple[str, tuple]]) -> None:
    """The figures walk to their cells all at the same time, in one beat (turns do not matter in a scene)."""

    def skipped(who, cell, refused: Refused) -> None:
        log.warning("cutscene walk of %s to %s skipped: %s", who, cell, refused.reason)

    work.stage.walk_together([(who, tuple(cell)) for who, cell in steps], WALK_REACH, skipped)


def _line(work, line: dict) -> None:
    try:
        work.stage.line(line["by"], line["text"], line.get("mood", ""))
    except Refused as refused:
        log.error("cutscene line by %s skipped: %s", line["by"], refused.reason)


def beat_ask(game, scene) -> str:
    said = []
    for line in scene.lines:
        fig = game.figures.get(line["by"])
        name = fig.name if fig else line["by"]
        said.append(f"{name}: {tags.spoken(line['text'])}")
    listed = "\n".join(said)
    return (
        f"The scene '{scene.title}' plays. The cast just said these lines, word for word:\n{listed}\n"
        f"Do not repeat them. Now play this beat: {scene.beat}\n"
        "Write 2 to 4 short lines (the narrator, or the cast standing here); end on a choice for the heroes. "
        f"The scene moves the cast itself. {NO_ACTIONS}"
    )
