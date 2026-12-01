"""Who lives now and what each one may do next (docs/decisions.md sections 2 and 2a). Pure: no lock, no table.

living(game, content) -> [Figure]           the non-hero figures standing in the party's sight, not following
                                            anyone, not the companion, not kept still (`"life": []`)
home_of(fig, content, homes) -> cell        its act cell, else where life first saw it (kept in `homes`)
hero_near(game, fig) -> Figure | None       the nearest standing hero within NEAR squares
options_of(fig, content, home, others, seen, spent) -> [Activity]   its written life (only where the party sees:
                                            seen live, a walk into the dark froze life out of sight), the idle life,
                                            and its written exchanges with a partner near (life_chats.py)
question(fig, options)                      the Clef choice question
state_of(game, content, figures, doing, now) -> str    what the model reads
"""

from dataclasses import dataclass

from game.content.model import Content
from game.rules import sight
from game.rules.board import standing
from game.rules.grid import cell_name, distance
from game.state.model import Figure, Game
from game.table.life_chats import exchanges
from game.table.life_places import place_cell

NEAR = 2  # squares: a hero this near makes a figure stop and face them
HEROES_NEAR = 8  # squares: the heroes the state names for a figure
PERSONA = 260  # characters of a persona the state keeps (input tokens are the cost)
LOOK = "look around"
SHUFFLE = "shuffle a step or two"
IDLE_EMOTES = {"foe": ("laugh", "snigger to themselves"), "person": ("think", "pause and think")}
CREATURE_EMOTE = ("jump", "bounce about")


@dataclass(frozen=True)
class Activity:
    kind: str  # do | turn | shuffle | emote | chat | away (walk off from `partner`'s invite)
    words: str
    goal: tuple[int, int] | None = None  # do: where it happens
    emote: str | None = None
    partner: str | None = None  # chat: with whom
    lines: tuple[str, ...] = ()  # chat: the written exchange, lines[0] by the figure, then turn about
    chat: int | None = None  # chat: its index in the person's `chats`


@dataclass(frozen=True)
class Pick:
    who: str
    activity: Activity
    reply: str = "join"  # a chat: how the partner answered the invite (life_invites.py)


def living(game: Game, content: Content) -> list[Figure]:
    shown = sight.in_sight(game, content)
    people = content.act.people
    out = []
    for fig in game.here():
        person = people.get(fig.id)
        if fig.side == "hero" or fig.follows is not None or fig.id == content.act.companion:
            continue
        if not standing(fig) or fig.id not in shown or (person is not None and person.life == ()):
            continue
        out.append(fig)
    return sorted(out, key=lambda f: f.id)


def home_of(fig: Figure, content: Content, homes: dict) -> tuple[int, int]:
    person = content.act.people.get(fig.id)
    if person is not None and person.zone == fig.zone:
        return person.cell
    return homes.setdefault(fig.id, fig.cell)


def hero_near(game: Game, fig: Figure) -> Figure | None:
    heroes = [h for h in game.here() if h.side == "hero" and standing(h) and distance(h.cell, fig.cell) <= NEAR]
    return min(heroes, key=lambda h: (distance(h.cell, fig.cell), h.id), default=None)


def options_of(
    fig: Figure, content: Content, home, others: list[Figure], seen=None, spent=frozenset(), game: Game | None = None
):
    """`seen`: the squares the party sees; a written activity whose place is not among them is left out. `spent`:
    the indexes of its exchanges played lately (not offered again yet)."""
    person = content.act.people.get(fig.id)
    zone = content.zones[fig.zone]
    written = person.life if person is not None and person.life else ()
    out = [_written(entry, zone, home) for entry in written]
    if seen is not None:
        out = [activity for activity in out if activity.goal in seen]
    emote, words = _idle_emote(fig, content)
    out += [Activity("turn", LOOK), Activity("shuffle", SHUFFLE), Activity("emote", words, emote=emote)]
    for chat in exchanges(fig, content, others, spent, game=game):
        out.append(Activity("chat", chat.words, partner=chat.partner, lines=chat.lines, chat=chat.index))
    return out


def _written(entry: dict, zone, home) -> Activity:
    goal = place_cell(zone, entry["at"]) if "at" in entry else home
    return Activity("do", entry["do"], goal=goal if isinstance(goal, tuple) else home, emote=entry.get("emote"))


def _idle_emote(fig: Figure, content: Content) -> tuple[str, str]:
    grim = getattr(content.act, "intensity", "") == "grim"
    if fig.side == "foe":
        return ("think", "watch silently") if grim else IDLE_EMOTES["foe"]
    if fig.kind == "person":
        return IDLE_EMOTES["person"]
    return ("think", "watch silently") if grim else CREATURE_EMOTE


def question(fig: Figure, options: list[Activity]) -> dict:
    criteria = {f"a{n}": activity.words for n, activity in enumerate(options)}
    return {
        "type": "choice",
        "instructions": f"What does {fig.name} do next? Stay in character.",
        "criteria": criteria,
    }


def state_of(game: Game, content: Content, figures: list[Figure], doing: dict, now: float) -> str:
    zone = content.zones[game.zone]
    lines = [f"Place: {zone.name}. Nobody speaks aloud: they go about their business silently."]
    for line in game.log[-2:]:
        lines.append(f"Last heard: {line.name}: {line.text[:160]}")
    for fig in figures:
        lines.append(_figure_line(game, content, fig, doing.get(fig.id), now))
    return "\n".join(lines)


def _figure_line(game: Game, content: Content, fig: Figure, doing, now: float) -> str:
    person = content.act.people.get(fig.id)
    about = (person.persona if person is not None and person.persona else fig.looks or fig.kind)[:PERSONA]
    now_doing = f"{doing[0]} for {int(now - doing[1])} s" if doing else "standing about"
    heroes = [h for h in game.here() if h.side == "hero" and distance(h.cell, fig.cell) <= HEROES_NEAR]
    near = ", ".join(f"{h.name} {distance(h.cell, fig.cell)} squares away" for h in heroes) or "none"
    return f"- {fig.name} ({fig.side}, at {cell_name(fig.cell)}): {about} Now: {now_doing}. Heroes near: {near}."
