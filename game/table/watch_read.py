"""What a figure watches, read by a player (docs/sight-and-sneak.md section 4): GET /api/watch?id=<figure>.

    watch(game, content, player_id, figure_id) -> dict   game/rules/watch_area.py area; or Refused

Any player with a seat, or the host (403 otherwise); a non-hero figure standing on the party's zone that the party
sees now (game/rules/sight.py in_sight), else 404 "Not in sight.". A read: nothing changes, no beat.
"""

from game.content.model import Content
from game.rules import sight, watch_area
from game.state.model import Game
from game.table import seats
from game.table.errors import NOT_YOURS, Refused

NOT_IN_SIGHT = "Not in sight."
NO_SEAT = "Take a hero first: only a player at the table can ask what a figure watches."


def watch(game: Game, content: Content, player_id: str, figure_id: str) -> dict:
    seated = any(s.owner == player_id for s in game.seats)
    if not seated and not seats.is_host(game, player_id):
        raise Refused(NOT_YOURS, NO_SEAT)
    fig = game.figures.get(figure_id)
    if fig is None or fig.side == "hero" or game.phase != "play" or fig.zone != game.zone:
        raise Refused(404, NOT_IN_SIGHT)
    if fig.status != "here" or fig.id not in sight.in_sight(game, content):
        raise Refused(404, NOT_IN_SIGHT)
    return watch_area.area(game, content, fig)
