"""A chat staged (docs/decisions.md section 2a): the exchange as written when the partner joins, else what is said
instead (life_invites.py), on a Stagehand.

    stage_chat(stage, pick, living_ids, chatting, walked_off) -> outcome   JOIN, BRUSH, AWAY or GONE
    away_spot(stage, fig, starter_id, home, reach) -> cell | None          where a partner walks off to

JOIN: both face each other and the `chat` cue plays the written lines. BRUSH: both face each other and one `chat`
cue plays the invite, the partner's brush-off and the starter's snub (`by` names each line's speaker, `emote` the
starter's at its last line). AWAY (the partner walked off this round): the starter turns to where it stood and says
its invite and its snub to nobody (no `with`). GONE (the partner left before the chat played: out of range, out
of sight, busy): the starter's snub only. With no line to say, only the emote plays: never an empty bubble.
"""

import logging

from game.rules import sight
from game.rules.board import end_test, standing
from game.rules.grid import distance, facing
from game.table.life_chats import CHAT_NEAR
from game.table.life_invites import AWAY, BRUSH, GONE, JOIN, said_of

log = logging.getLogger("game.table.life")

AWAY_REACH = 4  # squares from where it stands that a walk off may end


def stage_chat(stage, pick, living_ids: set, chatting: set, walked_off: dict) -> str:
    game = stage.game
    me, other = game.figures[pick.who], game.figures.get(pick.activity.partner)
    outcome = _outcome(pick, me, other, living_ids, chatting, walked_off)
    if outcome in (JOIN, BRUSH):
        chatting |= {me.id, other.id}
        me.facing = facing(me.cell, other.cell)
        other.facing = facing(other.cell, me.cell)
    elif other is not None:
        me.facing = facing(me.cell, walked_off.get(other.id, other.cell))  # where it was: nobody there now
    if outcome == JOIN:
        stage.cue("chat", who=me.id, lines=list(pick.activity.lines), ambient=True, **{"with": other.id})
        return outcome
    said = said_of(stage.content, pick, outcome, stage.rng)
    log.info("life: %s's chat with %s: %s, says %s, %s", me.id, pick.activity.partner, outcome, said.lines, said.emote)
    _say(stage, me, other if outcome == BRUSH else None, said)
    return outcome


def _outcome(pick, me, other, living_ids: set, chatting: set, walked_off: dict) -> str:
    if pick.reply == AWAY and other is not None and other.id in walked_off:
        return AWAY
    here = other is not None and other.id in living_ids and standing(other)
    if not here or {me.id, other.id} & chatting:
        return GONE
    if pick.reply in (BRUSH, AWAY):
        return BRUSH  # a walk off that could not be made is a brush-off where it stands
    return JOIN if distance(me.cell, other.cell) <= CHAT_NEAR else GONE


def _say(stage, me, other, said) -> None:
    if said.lines:
        fields = {"lines": list(said.lines), "by": list(said.by), "emote": said.emote, "ambient": True}
        if other is not None:
            fields["with"] = other.id
        stage.cue("chat", who=me.id, **fields)
    else:
        stage.cue("emote", False, who=me.id, emote=said.emote, ambient=True)
    if said.partner_emote and other is not None:
        stage.cue("emote", False, who=other.id, emote=said.partner_emote, ambient=True)


def away_spot(stage, fig, starter_id: str, home, reach: int):
    """A free square within AWAY_REACH of it and `reach` of its home, out of the starter's chat range; one the
    party sees when there is one (out of sight, life stops)."""
    starter = stage.game.figures[starter_id]
    zone = stage.content.zones[fig.zone]
    ok = end_test(stage.game, zone, fig.id)
    x, y = fig.cell
    span = range(-AWAY_REACH, AWAY_REACH + 1)
    near = [(x + dx, y + dy) for dy in span for dx in span]
    spots = [
        c
        for c in near
        if zone.on_map(c) and ok(c) and distance(c, starter.cell) > CHAT_NEAR and distance(c, home) <= reach
    ]
    seen = sight.seen(stage.game, stage.content)
    shown = [c for c in spots if c in seen]
    return stage.rng.choice(shown or spots) if spots else None
