"""A life round's picks, staged on a Stagehand (docs/decisions.md sections 2 and 2a): silent, checked moves.

    stage_picks(stage, picks, homes, living_ids) -> None   turns first, then every walk in one beat (a partner's
                                                         walk off too), then the chats, then the emotes
    face_heroes(stage, figures) -> [ids]                 a figure with a hero within NEAR squares turns to them

Life's cue beats carry `"ambient": true`: the board plays them without holding the beat queue (a hero's own walk
never waits behind a townsperson's). A walk goes to a free square near its goal and never farther from the
figure's home than REACH (a foe's FOE_REACH); a walk that cannot be made is skipped and logged. A chat plays as its
partner answered the invite (life_stage_chat.py: written lines in bubbles on the board, never voiced).
"""

import logging

from game.rules import sight, walk
from game.rules.board import end_test
from game.rules.grid import distance, facing
from game.table import stage_moves
from game.table.life_options import Activity, Pick, hero_near
from game.table.life_stage_chat import away_spot, stage_chat

log = logging.getLogger("game.table.life")

REACH = 13  # squares from home: a written place is at most 10 away, and a walk ends within 3 of it
FOE_REACH = 2  # a foe keeps beside its post
SHUFFLE = 2  # squares from home a shuffle goes
BUDGET = 20  # squares one life walk may cover
TURNS = tuple(range(0, 360, 45))
WALKS = ("do", "shuffle", "away")  # activities that walk somewhere


def stage_picks(stage, picks: list[Pick], homes: dict, living_ids: set) -> dict[str, str]:
    walks, chats, emotes = [], [], []
    left = {}  # a partner walking off -> where it stood
    for pick in picks:
        fig = stage.game.figures[pick.who]
        kind = pick.activity.kind
        if kind == "turn":
            _look_around(stage, fig)
        elif kind == "chat":
            chats.append(pick)
        elif kind in WALKS:
            goal = _goal(stage, fig, pick.activity, homes[pick.who])
            if goal is not None and goal != fig.cell:
                walks.append((pick.who, goal))
                left[pick.who] = fig.cell
        if pick.activity.emote and kind in ("do", "emote"):
            emotes.append((pick.who, pick.activity.emote))
    moved = _walk_all(stage, walks)
    walked_off = {who: left[who] for who in moved if _walking_off(picks, who)}
    chatting: set = set()
    outcomes: dict[str, str] = {}
    for pick in chats:
        outcomes[pick.who] = stage_chat(stage, pick, living_ids, chatting, walked_off)
    for who, emote in emotes:
        stage.cue("emote", False, who=who, emote=emote, ambient=True)
    return outcomes


def _walking_off(picks: list[Pick], who: str) -> bool:
    return any(p.who == who and p.activity.kind == "away" for p in picks)


def face_heroes(stage, figures) -> list[str]:
    turned = []
    for fig in figures:
        hero = hero_near(stage.game, fig)
        if hero is None:
            continue
        wanted = facing(fig.cell, hero.cell)
        if fig.facing != wanted:
            stage.game.figures[fig.id].facing = wanted
            stage.record("state", what="face", who=fig.id)
            turned.append(fig.id)
    return turned


def _look_around(stage, fig) -> None:
    fig.facing = stage.rng.choice([d for d in TURNS if d != fig.facing])
    stage.record("state", what="face", who=fig.id)


def _goal(stage, fig, activity: Activity, home):
    game, zone = stage.game, stage.content.zones[fig.zone]
    reach = _reach(fig)
    if activity.kind == "shuffle":
        return _shuffle_spot(stage, fig, zone, home)
    if activity.kind == "away":
        return away_spot(stage, fig, activity.partner, home, reach)
    return _spot(game, zone, fig, activity.goal or home, home, reach)


def _reach(fig) -> int:
    return FOE_REACH if fig.side == "foe" else REACH


def _spot(game, zone, fig, target, home, reach):
    """The free square nearest `target` (by path) within `reach` of home, or None."""
    ok = end_test(game, zone, fig.id)
    if (ok(target) or target == fig.cell) and distance(target, home) <= reach:
        return target
    spots = [c for c in walk.free_spots(game, zone, target, ignore=(fig.id,)) if distance(c, home) <= reach]
    return spots[0] if spots else None


def _shuffle_spot(stage, fig, zone, home):
    ok = end_test(stage.game, zone, fig.id)
    x, y = home
    near = [(x + dx, y + dy) for dy in range(-SHUFFLE, SHUFFLE + 1) for dx in range(-SHUFFLE, SHUFFLE + 1)]
    spots = [c for c in near if c != fig.cell and zone.on_map(c) and ok(c)]
    seen = sight.seen(stage.game, stage.content)
    shown = [c for c in spots if c in seen]  # it stays where the party sees it: out of sight, life stops
    return stage.rng.choice(shown or spots) if spots else None


def _walk_all(stage, steps) -> set[str]:
    """Every walk at the same time, in one ambient walk cue; the ids of those who walked."""
    moves = []
    for who, goal in steps:
        found = walk.walk(stage.game, stage.content, who, goal, BUDGET)
        if isinstance(found, str):
            log.info("life: %s stays put: %s", who, found)
            continue
        moves.append(stage_moves.move_of(who, found[0]))
    if len(moves) == 1:
        stage.cue("walk", who=moves[0]["who"], path=moves[0]["path"], ambient=True)
    elif moves:
        stage.cue("walk", moves=moves, ambient=True)
    return {move["who"] for move in moves}
