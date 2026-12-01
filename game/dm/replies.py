"""The DM's ready replies (docs/action-panel.md section 2): 0 to 4 short lines a player may send with one click as
the hero's words, from the reply's top-level "replies". Each is linted like a narrator line (game/dm/lint.py) against
the board after the reply's steps, and is also dropped when it names a person, a kind of creature or a thing the
board does not show (the lint is made for told lines; a reply is an offer: "Ask Snikk about the toll" while Snikk is
in another zone, "Draw my sword" with no sword about). A refused reply is dropped, never repaired, never voiced.

    wanted(raw) -> [str]                  the lines asked for: text, trimmed, at most MAX_LENGTH, no repeats, at most 4
    kept(raw, game, content) -> [str]     those the board can show
"""

import re

from game.content.model import Content
from game.dm.lint import lint
from game.dm.reply import Say
from game.rules import sight
from game.state.model import Game

MAX_REPLIES = 4
MAX_LENGTH = 60
WORD = re.compile(r"[a-z']+")
TOPIC = re.compile(
    r"\b(?:ask(?:\s+\w+){0,2}\s+(?:about|for)"
    r"|(?:talk|speak|tell(?:\s+\w+){0,2}|inquire|hear|know|learn|question(?:\s+\w+){0,2})\s+(?:about|of)"
    r"|(?:look|search)\s+for"
    r"|mention"
    r"|(?:where|who)\s+(?:is|are|was|were))\b(.*)$",
    re.I,
)


def wanted(raw: object) -> list[str]:
    items = raw.get("replies") if isinstance(raw, dict) else None
    if not isinstance(items, list):
        return []
    found: list[str] = []
    for item in items:
        text = " ".join(item.split()) if isinstance(item, str) else ""
        if text and len(text) <= MAX_LENGTH and text.lower() not in [f.lower() for f in found]:
            found.append(text)
    return found[:MAX_REPLIES]


def kept(raw: object, game: Game, content: Content) -> list[str]:
    unseen_all, unseen_kinds = _unseen(game, content)
    out = []
    for text in wanted(raw):
        if _names_unseen(text, unseen_all, unseen_kinds) or lint(Say("narrator", text), game, content):
            continue
        out.append(text)
    return out


def _names_unseen(text: str, unseen_all: set[str], unseen_kinds: set[str]) -> bool:
    """Known act NPCs and catalogue items may be asked/talked about ("Ask about Father Emeric", "Ask for the key")."""
    found = TOPIC.search(text)
    if found is None:
        return bool(set(WORD.findall(text.lower())) & unseen_all)
    before = set(WORD.findall(text[: found.start(1)].lower()))
    topic = set(WORD.findall(found.group(1).lower()))
    return bool((before & unseen_all) or (topic & unseen_kinds))


def _unseen(game: Game, content: Content) -> tuple[set[str], set[str]]:
    """(all unseen name/kind/item words, unseen kind words only)."""
    shown_ids = sight.in_sight(game, content)
    shown = [f for f in game.here() if f.id in shown_ids]
    held = {h.item for f in shown for h in [*f.holds.values(), *f.wears.values(), *f.pack]}
    held |= {g.item for g in game.ground if g.zone == game.zone}
    named = [p.name for p in content.act.people.values()] + [h.get("name", "") for h in content.heroes.values()]
    seen = _words([f.name for f in shown]) | _kind_words(content, {f.kind for f in shown})
    seen |= _item_words(content, held)
    unseen_kinds = _kind_words(content, content.kinds) - seen
    every = _words(named) | _kind_words(content, content.kinds) | _item_words(content, content.items)
    return every - seen, unseen_kinds


def _words(names) -> set[str]:
    return {w for name in names for w in WORD.findall(str(name).lower()) if len(w) > 2 and w != "the"}


def _kind_words(content: Content, kinds) -> set[str]:
    out = set()
    for kind in kinds:
        name = str((content.kinds.get(kind) or {}).get("name", kind)).lower()
        out |= {name, f"{name}s"}
    return out


def _item_words(content: Content, items) -> set[str]:
    return {str(w).lower() for item in items for w in (content.items.get(item) or {}).get("words", [item])}
