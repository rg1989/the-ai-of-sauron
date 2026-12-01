"""What every act is made of: its fields, its one-line rule, its apply, and the context of one answer.

An act module exports ACT = Act(name, fields, doc, apply). `apply(stage, fields, ctx)` checks the action against
the state and changes it through the stagehand (game/table/stagehand.py), or raises Refused with a sentence the
brain can act on in its repair round. The helpers here turn ids, place names and cells from the DM into figures and
squares, refusing with what to use instead.
"""

from collections.abc import Callable
from dataclasses import dataclass, field

from game.dm.board_text import named_places
from game.rules.grid import parse_cell
from game.table.refusal import Refused

MAX_SPAWNS = 2  # a reply
MAX_CHECKS = 2  # an answer (the check hop)


@dataclass(frozen=True)
class Field:
    name: str
    help: str
    kind: str = "text"  # text | int | list | choice
    required: bool = True
    choices: tuple[str, ...] = ()
    low: int | None = None  # an int field's least and greatest value (the reply refuses others)
    high: int | None = None

    def spec(self) -> tuple:
        """What the reply check and the schema read: two acts that share a field name must agree on it."""
        return (self.kind, self.choices, self.low, self.high)


@dataclass(frozen=True)
class Act:
    name: str
    fields: tuple[Field, ...]
    doc: str  # the one-line rule the DM reads
    apply: Callable
    engine: bool = False  # may run in an engine ask (no player spoke): it changes nothing a player decides


@dataclass
class Ctx:
    """One answer's context: the hero whose player spoke, and what the acts of the reply did so far."""

    hero: str | None = None
    said: str | None = None  # the player's own words (None in an engine ask)
    spawned: int = 0  # spawns in this reply
    checks: int = 0  # checks rolled in this answer
    stole: bool = False  # a steal was rolled in this answer: no second steal, no Sleight of Hand check
    used: bool = False  # an act used the speaking hero's action (an attack, check, catch, give, pick up, drop)
    result: str | None = None  # the RESULT line of the check this reply ended on
    end_turn: bool = False
    travelled: bool = False
    stop: bool = False  # the steps end here (a check, a travel, end_turn)
    hp_before: dict = field(default_factory=dict)  # figure id -> hp when the answer began (a heal told needs one)


def figure(stage, fid: str, field: str = "who"):
    """The figure standing here with that id, or Refused naming what to use."""
    fig = stage.game.figures.get(str(fid))
    if fig is None or fig.zone != stage.game.zone or fig.status != "here":
        return _not_here(stage, fid, field)
    return fig


def _not_here(stage, fid: str, field: str):
    named = [f for f in stage.game.here() if f.name.lower() == str(fid).lower()]
    if named:
        raise Refused(f"'{fid}' is a name: use the id {named[0].id} in '{field}'.")
    raise Refused(f"'{fid}' is not on the BOARD: '{field}' is the id of a figure standing here (or spawn them).")


def hero_of_player(stage, fig, ctx: Ctx, doing: str) -> None:
    """A hero acts only when their own player asked."""
    if fig.side == "hero" and fig.id != ctx.hero:
        speaker = stage.game.figures.get(ctx.hero) if ctx.hero else None
        who = f"only {speaker.name}'s player spoke" if speaker else "no player spoke"
        raise Refused(f"{fig.name} {doing} only when their player says so: {who}.")


def fighting_out_of_turn(stage, fig) -> bool:
    """A member of the fight whose turn it is not."""
    battle = stage.game.fight
    return battle is not None and fig.id in battle.order and battle.current != fig.id


def on_heros_turn(stage, ctx: Ctx) -> bool:
    battle = stage.game.fight
    return battle is not None and ctx.hero is not None and battle.current == ctx.hero


def goal_of(stage, to: str):
    """A walk's goal: a figure id here, a cell name, or a named place of the zone (any case, "the" or not)."""
    if str(to) in stage.game.figures:
        return str(to)
    try:
        return parse_cell(str(to))
    except ValueError:
        pass
    zone = stage.content.zones[stage.game.zone]
    places = [(p["name"], tuple(p["at"])) for p in zone.places] + named_places(zone)
    names = named(str(to), [name for name, _ in places])
    if len(names) == 1:
        return next(cell for name, cell in places if name == names[0])
    if names:
        raise Refused(f"'{to}' fits several places: {'; '.join(names[:6])}. Use the full name or a cell.")
    raise Refused(f"There is no place called {to} here: use a figure id, a named place on the BOARD or a cell.")


def named(wanted: str, names: list[str]) -> list[str]:
    """The names a name from the DM means: the one it spells (any case, "the" or not), else every name that has
    all its words. Never part of a word: "pon" is not "pond". More than one: the DM must say which."""
    key = plain(wanted)
    exact = [name for name in names if plain(name) == key]
    if exact:
        return exact[:1]
    words = set(key.split())
    found = [name for name in names if words and words <= set(plain(name).split())]
    return list(dict.fromkeys(found))


def plain(words: str) -> str:
    text = str(words).lower().replace("'", "")
    for mark in "(),.:;":
        text = text.replace(mark, " ")
    return " ".join(text.split()).removeprefix("the ")
