"""Figures made from the content: a placed person or creature, a ready hero's sheet, a newcomer of a catalogue kind.

Shared by the stagehand (spawn) and the game setup (every placed person, one hero per seat). An attack entry of the
content may carry more keys than the state keeps (a damage `type`); only the Attack fields are taken.
"""

from dataclasses import fields

from game.content.model import Content, Person
from game.rules import sheet as derive
from game.rules.sheets import gear_of_sheet, put_numbers
from game.state.model import Attack, Figure, Held

ATTACK_FIELDS = frozenset(f.name for f in fields(Attack))


def attacks_of(entries) -> list[Attack]:
    return [Attack(**{k: v for k, v in entry.items() if k in ATTACK_FIELDS}) for entry in entries or ()]


def held_of(slots: dict) -> dict[str, Held]:
    """{"right": {"item", "skin"?}} as Held items."""
    return {slot: Held(entry["item"], entry.get("skin")) for slot, entry in (slots or {}).items()}


def figure_of_person(person: Person) -> Figure:
    """A person the act places, standing where the act puts them."""
    stats = person.stats
    return Figure(
        id=person.id,
        name=person.name,
        kind=person.kind,
        model=person.model,
        zone=person.zone,
        cell=tuple(person.cell),
        side=person.side,
        hp=int(stats.get("hp", 4)),
        max_hp=int(stats.get("hp", 4)),
        ac=int(stats.get("ac", 10)),
        speed=int(stats.get("speed", 6)),
        init=int(stats.get("init", 0)),
        attacks=attacks_of(stats.get("attacks")),
        holds=held_of(person.holds),
        wears=held_of(person.wears),
        looks=person.looks,
        posted=person.posted,
        follows=person.follows,
        voice=person.voice,
        group=person.group,
        sight=person.sight,
        facing=person.facing,
        cone=person.cone,
        blindsight=person.blindsight,
    )


def figure_of_hero(sheet: dict, seat: int | None, zone: str, cell, content: Content | None = None) -> Figure:
    """A hero from its sheet (content/heroes/<id>.json), on a seat: it holds and wears what the sheet says (its
    `armor` on the body), every other carried thing is in its pack (game/rules/sheets.py). With the content's
    rules every number is derived by the book (game/rules/sheet.py), at full health."""
    holds, wears, pack = gear_of_sheet(sheet)
    fig = Figure(
        id=sheet["id"],
        name=sheet["name"],
        kind="hero",
        model=sheet["model"],
        zone=zone,
        cell=(int(cell[0]), int(cell[1])),
        side="hero",
        hp=int(sheet["hp"]),
        max_hp=int(sheet["hp"]),
        ac=int(sheet["ac"]),
        speed=int(sheet["speed"]),
        init=int(sheet.get("init", 0)),
        attacks=attacks_of(sheet.get("attacks")),
        checks=dict(sheet.get("checks", {})),
        holds=holds,
        wears=wears,
        looks=sheet.get("looks", ""),
        seat=seat,
        voice=sheet.get("voice", sheet["id"]),
        pack=pack if content is not None else [],
    )
    if content is not None and content.rules:
        found = derive.numbers(sheet, holds, wears, fig.pack, content)
        put_numbers(fig, sheet, found, content)
        fig.hp = fig.max_hp
    return fig


def figure_of_kind(content: Content, kind_id: str, fid: str, name: str, zone: str, cell, side: str) -> Figure:
    """A newcomer of a catalogue kind (spawn): the kind's model, voice, numbers and looks, its own name."""
    kind = content.kinds[kind_id]
    stats = kind.get("stats", {})
    model = kind.get("model", "")
    return Figure(
        id=fid,
        name=name,
        kind=kind_id,
        model=model,
        zone=zone,
        cell=(int(cell[0]), int(cell[1])),
        side=side,
        hp=int(stats.get("hp", 4)),
        max_hp=int(stats.get("hp", 4)),
        ac=int(stats.get("ac", 10)),
        speed=int(stats.get("speed", 6)),
        init=int(stats.get("init", 0)),
        attacks=attacks_of(stats.get("attacks")),
        looks=content.figures.get(model, {}).get("looks", ""),
        voice=kind.get("voice", ""),
        sight=int(kind.get("sight", 4)),
        cone=int(kind.get("cone", 180)),
        blindsight=int(kind.get("blindsight", 0)),
    )
