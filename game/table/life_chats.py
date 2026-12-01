"""Which written exchanges a living figure may start now (docs/decisions.md section 2a). Pure: no lock, no table.

    exchanges(fig, content, others, spent) -> [Exchange]    its fresh exchanges whose partner stands near, at most
                                                         OFFERED, in the act's order
    chat_seconds(lines) -> float                         how long the board shows the exchange

An exchange `{"with": <person id>}` fits only that person; `"anyone"` fits the nearest living figure that chats
(a person of the act with `chats`, or any `person`) on the same side of the fight (a foe chats with foes, the rest
with the rest). The partner stands within CHAT_NEAR squares and is living (so the party sees both). `spent`: the
indexes of its exchanges played in the last AGAIN seconds (life.py keeps them): not offered again yet.
"""

from dataclasses import dataclass

from game.content.model import Content
from game.rules.board import open_doors
from game.rules.grid import distance, line_of_sight
from game.state.model import Figure, Game

CHAT_NEAR = 3  # squares: two living figures this near may chat
OFFERED = 2  # chat options in one question at most (so the rest of its life still gets picked)
AGAIN = 600.0  # seconds before the same exchange is offered to the same figure again
ANYONE = "anyone"
WORDS = "chat with {name}: '{line}'"
# The board's timing (web/js/board/figures/chat-bubbles.js lineMs and GAP_MS), in ms.
BASE_MS = 1000
PER_CHAR_MS = 60
MIN_MS = 1800
MAX_MS = 4800
GAP_MS = 300


@dataclass(frozen=True)
class Exchange:
    index: int  # in the person's `chats`
    partner: str
    words: str  # the option the decider reads
    lines: tuple[str, ...]


def exchanges(
    fig: Figure, content: Content, others: list[Figure], spent=frozenset(), game: Game | None = None
) -> list[Exchange]:
    person = content.act.people.get(fig.id)
    if person is None or not person.chats:
        return []
    zone = content.zones.get(fig.zone)
    doors = open_doors(game, fig.zone) if game is not None else frozenset()
    near = sorted(
        (
            o
            for o in others
            if o.id != fig.id
            and distance(o.cell, fig.cell) <= CHAT_NEAR
            and (zone is None or line_of_sight(zone, fig.cell, o.cell, doors))
        ),
        key=_by(fig),
    )
    out = []
    for index, entry in enumerate(person.chats):
        if index in spent or not _allowed_now(entry, game):
            continue
        partner = _partner(fig, entry.get("with"), near, content)
        if partner is None:
            continue
        lines = tuple(entry["lines"])
        out.append(Exchange(index, partner.id, WORDS.format(name=partner.name, line=lines[0]), lines))
        if len(out) == OFFERED:
            break
    return out


def _allowed_now(entry: dict, game: Game | None) -> bool:
    if game is None:
        return True
    when = entry.get("when")
    if isinstance(when, dict) and when.get("quest") and game.quests.get(when["quest"]) != "done":
        return False
    until = entry.get("until")
    if isinstance(until, dict) and until.get("quest") and game.quests.get(until["quest"]) == "done":
        return False
    return True


def _partner(fig: Figure, wanted, near: list[Figure], content: Content) -> Figure | None:
    if wanted != ANYONE:
        return next((o for o in near if o.id == wanted and _same_side(fig, o)), None)
    return next((o for o in near if _chats(o, content) and _same_side(fig, o)), None)


def _chats(other: Figure, content: Content) -> bool:
    person = content.act.people.get(other.id)
    return other.kind == "person" or (person is not None and bool(person.chats))


def _same_side(a: Figure, b: Figure) -> bool:
    return (a.side == "foe") == (b.side == "foe")


def _by(fig: Figure):
    return lambda other: (distance(other.cell, fig.cell), other.id)


def line_ms(line: str) -> int:
    return max(MIN_MS, min(MAX_MS, BASE_MS + PER_CHAR_MS * len(line)))


def chat_seconds(lines) -> float:
    if not lines:
        return 0.0
    return (sum(line_ms(line) for line in lines) + GAP_MS * (len(lines) - 1)) / 1000
