"""The check of an act's mature setting (docs/notes/mature.md): the act's `rating` is "mature" or absent, its `mature`
lines are texts of a mature act, and a person's `romance` is only in a mature act and is written whole: what draws
them, how fast they warm, what they refuse, whom they are jealous of and whom they guard (people of the act) and the
interlude card they play (a painting that exists). In a mature act no person is written as a child
(game/content/check_adults.py).

    problems(content, art_root) -> [problem]
"""

from pathlib import Path

from game.content import check_adults
from game.content.mature import PACES, RATING, card_file
from game.content.model import Content, Person

OPEN = 'add "rating": "mature"'


def problems(content: Content, art_root) -> list[str]:
    act = content.act
    out = _rating(act) + _lines(act)
    for person in act.people.values():
        out += _romance(content, person, Path(art_root))
    if act.rating == RATING:
        out += check_adults.problems(content)
    return out


def _rating(act) -> list[str]:
    if act.rating in ("", RATING):
        return []
    return [f'act {act.id}: the rating is "mature" or left out, not {act.rating!r}']


def _lines(act) -> list[str]:
    lines = act.mature
    if not lines:
        return []
    if act.rating != RATING:
        return [f"act {act.id}: mature lines are for a mature act: {OPEN} or leave them out"]
    if not isinstance(lines, tuple):
        return [f"act {act.id}: mature is a list of lines, not {lines!r}"]
    out = []
    for n, line in enumerate(lines, start=1):
        if not isinstance(line, str):
            out.append(f"act {act.id}: mature line {n} is a text, not {line!r}")
        elif not line.strip():
            out.append(f"act {act.id}: mature line {n} is empty: write it or leave it out")
    return out


def _romance(content: Content, person: Person, art_root: Path) -> list[str]:
    romance = person.romance
    if romance is None:
        return []
    if content.act.rating != RATING:
        return [f"{person.id}: romance is for a mature act: {OPEN} to the act or leave it out"]
    if not isinstance(romance, dict):
        return [f"{person.id}: romance is an object {{draws, pace, refuses, jealous_of, card}}, not {romance!r}"]
    out = _text(person.id, romance, "draws", "what draws them to someone")
    if romance.get("pace") not in PACES:
        out.append(f"{person.id}: romance pace is slow, steady or quick, not {romance.get('pace')!r}")
    out += _text(person.id, romance, "refuses", "what they will not do or accept")
    out += _people(content, person.id, romance.get("jealous_of", []), "jealous_of")
    out += _people(content, person.id, romance.get("guards", []), "guards")
    return out + _card(content.act.id, person.id, romance.get("card"), art_root)


def _text(pid: str, romance: dict, key: str, what: str) -> list[str]:
    value = romance.get(key)
    if value is None or (isinstance(value, str) and not value.strip()):
        return [f"{pid}: romance {key} is empty: write {what}"]
    if not isinstance(value, str):
        return [f"{pid}: romance {key} is a text ({what}), not {value!r}"]
    return []


def _people(content: Content, pid: str, named, key: str) -> list[str]:
    """`jealous_of` and `guards`: lists of other people of the act."""
    if not isinstance(named, list):
        return [f"{pid}: romance {key} is a list of person ids, not {named!r}"]
    out = []
    for other in named:
        if other == pid:
            out.append(f"{pid}: romance {key} names {pid} itself")
        elif other not in content.act.people:
            out.append(f"{pid}: romance {key} names {other}, who is not a person of the act")
    return out


def _card(act_id: str, pid: str, card, art_root: Path) -> list[str]:
    if not isinstance(card, str) or not card.strip():
        return [f"{pid}: romance card is empty: name an interlude card ({card_file(act_id, '<card>')})"]
    if not (art_root / card_file(act_id, card)).is_file():
        return [f"{pid}: romance card {card_file(act_id, card)} is missing"]
    return []
