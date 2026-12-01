"""The game on disk at start (docs/integration.md section 1): load the save, or keep a bad one aside; then go on.

    load(path) -> (game | None, interrupted cutscene id | None)   None: no save, or one that cannot be read
    of_known_campaign(game, contents, path) -> game | None         None: a game in play of a campaign not held
    unfinished_scene(game, content, interrupted) -> Cutscene | None

A save that cannot be read is renamed `current.bad-<time>.json`, never overwritten by the new game. A game saved
inside a cutscene loads with no cutscene on, and the scene plays again from its start (`play_scene`). So does a
start or arrival scene that is due and was never played (a restart during `open_game` or `arrive`). A game in play
whose campaign (its act) the content no longer has is refused: the save is renamed `current.unknown-<time>.json`, the
log says so in a plain sentence and the table starts at the menu.
"""

import logging
import time
from collections.abc import Mapping
from pathlib import Path

from game.content.model import Content, Cutscene
from game.state import store
from game.state.model import Game
from game.table import triggers

log = logging.getLogger("game.table.saved")


def load(path: Path) -> tuple[Game | None, str | None]:
    if not path.is_file():
        return None, None
    try:
        game = store.load(path)
    except (OSError, ValueError, TypeError, KeyError) as bad:
        kept = path.with_name(f"current.bad-{time.strftime('%Y%m%d-%H%M%S')}.json")
        path.replace(kept)
        log.error("the save %s cannot be read (%s): kept as %s, a new game", path, bad, kept)
        return None, None
    interrupted, game.cutscene = game.cutscene, None
    log.info("loaded %s (%s, v%d)", path, game.id, game.v)
    return game, interrupted


def of_known_campaign(game: Game | None, contents: Mapping[str, Content], path: Path) -> Game | None:
    if game is None or game.phase != "play" or game.act in contents:
        return game
    kept = path.with_name(f"current.unknown-{time.strftime('%Y%m%d-%H%M%S')}.json")
    if path.is_file():
        path.replace(kept)
    log.error(
        "The saved game plays the story %s, which this content does not have: it is kept as %s, and the table "
        "starts at the menu.",
        game.act,
        kept.name,
    )
    return None


def unfinished_scene(game: Game, content: Content, interrupted: str | None) -> Cutscene | None:
    """The cutscene the save was in, else a start or arrival scene that is due and never played."""
    if game.phase != "play" or game.fight is not None:
        return None
    named = [s for s in content.act.cutscenes if s.id == interrupted and s.id not in game.played]
    if named:
        return named[0]
    return triggers.due(game, content, "begin") or triggers.due(game, content, "arrive")
