"""A world's picture sheet, content/worlds/<world>/pictures.json: the act its scene cards belong to, one painting
style, and each card's kind, aspect and text (and a style of its own when it needs one, as a ground does).

    {"act": "the-invitation", "style": "...",
     "cards": {"cover": {"kind": "cover", "aspect": "16:9", "text": "..."},
               "ground-karnholt": {"kind": "ground", "aspect": "4:3", "style": "...", "text": "..."}}}

Kinds: cover (the story card), cutscene (a cutscene's title card), interlude (a card the act shows between
scenes) and ground (a zone's painted ground; its id is ground-<zone>).

    load(roots, world) -> Pictures        PicturesError (a plain sentence) when the sheet is missing or wrong
    pick(pictures, ids) -> [Card]         every card when ids is empty; PicturesError for an id the sheet lacks
    text_of(pictures, card) -> the text it is painted from: the card's style or the sheet's, a space, its text
"""

import json
from dataclasses import dataclass

from tools.figures.gemini import ASPECTS
from tools.figures.roots import Roots

SCENE_KINDS = ("cover", "cutscene", "interlude")
KINDS = (*SCENE_KINDS, "ground")
GROUND = "ground-"


class PicturesError(Exception):
    pass


@dataclass(frozen=True)
class Card:
    id: str
    kind: str
    aspect: str
    text: str
    style: str | None = None

    @property
    def zone(self) -> str | None:
        """A ground card's zone: its id after "ground-"."""
        return self.id[len(GROUND) :] if self.kind == "ground" else None


@dataclass(frozen=True)
class Pictures:
    world: str
    act: str
    style: str
    cards: dict[str, Card]


def path_of(roots: Roots, world: str):
    return roots.content / "worlds" / world / "pictures.json"


def load(roots: Roots, world: str) -> Pictures:
    path = path_of(roots, world)
    if not path.is_file():
        raise PicturesError(f"{world} has no picture sheet: {path} is missing.")
    try:
        doc = json.loads(path.read_text())
    except json.JSONDecodeError as bad:
        raise PicturesError(f"{path} is not JSON: {bad}") from None
    problems = []
    cards = {cid: _card(cid, row, problems) for cid, row in (doc.get("cards") or {}).items()}
    if not str(doc.get("style", "")).strip():
        problems.append("the sheet has no style text")
    act = str(doc.get("act") or "").strip()
    if not act and any(card.kind in SCENE_KINDS for card in cards.values()):
        problems.append('the sheet has no act (a scene card goes to art/cutscenes/<act>/): add "act": "<act id>"')
    if problems:
        raise PicturesError(f"{path}: " + "; ".join(problems) + ".")
    return Pictures(world, act, doc["style"], cards)


def _card(cid: str, row: dict, problems: list[str]) -> Card:
    kind = row.get("kind")
    if kind not in KINDS:
        problems.append(f"{cid}: kind {kind!r} is not one of {', '.join(KINDS)}")
    elif kind == "ground" and (not cid.startswith(GROUND) or cid == GROUND):
        problems.append(f"{cid}: a ground card's id is ground-<zone>")
    aspect = row.get("aspect")
    if aspect not in ASPECTS:
        problems.append(f"{cid}: aspect {aspect!r} is not one of {', '.join(ASPECTS)}")
    if not str(row.get("text", "")).strip():
        problems.append(f"{cid}: no text")
    style = row.get("style")
    if style is not None and not str(style).strip():
        problems.append(f"{cid}: its own style is empty (leave it out to use the sheet's)")
    return Card(cid, kind or "", aspect or "", row.get("text", ""), style)


def pick(pictures: Pictures, ids: list[str]) -> list[Card]:
    if not ids:
        return list(pictures.cards.values())
    unknown = [cid for cid in ids if cid not in pictures.cards]
    if unknown:
        known = ", ".join(pictures.cards)
        raise PicturesError(f"The picture sheet of {pictures.world} has no {', '.join(unknown)} (it has {known}).")
    return [pictures.cards[cid] for cid in ids]


def text_of(pictures: Pictures, card: Card) -> str:
    return (card.style or pictures.style).strip() + " " + card.text.strip()
