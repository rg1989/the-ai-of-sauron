"""The BOARD block: exactly what stands in the party's zone, told to the DM before every reply (SPEC section 6).

Numbers players must not hear (hp, ac) are never printed; hurt is said in words. Cells are printed because the
actions need them, with the standing instruction never to say one aloud. Distances are Chebyshev squares.
"""

from functools import lru_cache
from pathlib import Path

from game.content.model import Content, Exit, Zone
from game.content.setpieces import load_sets
from game.dm import board_bonds
from game.dm.board_gone import gone_lines
from game.rules import sight, spared, spellbook, stock
from game.rules.grid import cell_name, distance
from game.state.model import Cell, Figure, Game, Held

SNEAKING = " (sneaking)"  # after a sneaking hero's name (docs/sight-and-sneak.md section 2)
NEAR_PARTY = 12  # named places and sets this close to a hero are listed
TOLD_AREA = 24  # a place of the zone this close to a hero is told with its description; farther, by name
BY = 2  # a figure this close to a place stands "by" it
ONLY_THESE = (
    "Only these are here. Nobody and nothing else exists in this zone. To bring someone or something new, "
    "use spawn or give."
)
OUT_OF_SIGHT = (
    "Only what the party sees is listed, and only the places it has seen. Someone out of sight cannot be seen or "
    "heard: to have them speak or act where the heroes see it, walk them into sight first."
)
HEADER = "BOARD (cells are for actions only: never say a cell aloud)"


def hp_words(hp: int, max_hp: int, down: bool) -> str:
    if down or hp <= 0:
        return "down"
    if hp >= max_hp:
        return "fine"
    if hp * 2 > max_hp:
        return "hurt"
    return "badly hurt"


@lru_cache(maxsize=8)
def _abouts_in(folder: str) -> dict[str, str]:
    return {set_id: data.get("about", "") for set_id, data in load_sets(folder).items()}


def set_abouts(content: Content) -> dict[str, str]:
    """The kit's one-line description of each set (content/kit/sets/<id>.json "about"), by set id."""
    return _abouts_in(str(Path(content.root) / "kit" / "sets"))


def area_places(zone: Zone) -> list[tuple[str, Cell]]:
    """The zone's own named parts (Zone.places: Well Lane, the Bloomfest Square)."""
    return [(place["name"], tuple(place["at"])) for place in zone.places]


def thing_places(zone: Zone) -> list[tuple[str, Cell, str]]:
    """Named things of the zone with a square and a set id ("" if not a set): objects, doors, buildings, sets."""
    places = [(obj["name"], cell, "") for cell, obj in zone.objects.items()]
    places += [(door.name, door.cells[0], "") for door in zone.doors]
    for building in zone.diorama.get("buildings", []):
        x, y, w, h = building["box"]
        name = building.get("name") or building["id"].replace("-", " ").title()
        places.append((name, (x + w // 2, y + h // 2), ""))
    for model in zone.diorama.get("models", []):
        x, z = model["at"]
        places.append((model.get("name") or model["set"].replace("-", " "), (int(x), int(z)), model["set"]))
    return places


def named_places(zone: Zone) -> list[tuple[str, Cell]]:
    """Every named place of the zone with its square: its areas first, then objects, doors, buildings, sets."""
    return area_places(zone) + [(name, cell) for name, cell, _ in thing_places(zone)]


def nearest_place(zone: Zone, cell: Cell) -> str:
    places = [(distance(cell, at), name) for name, at in named_places(zone)]
    if not places:
        return "open ground"
    far, name = min(places)
    if far <= BY:
        return f"by {name}"
    return f"nearest place {name}, {far} squares"


def item_name(content: Content, held: Held) -> str:
    return content.items.get(held.item, {}).get("name", held.item)


def slots(content: Content, things: dict[str, Held], hand: bool) -> str:
    if not things:
        return "nothing"
    words = []
    for slot, held in things.items():
        label = f"{slot} hand" if hand else slot
        words.append(f"{label}: {item_name(content, held)}")
    return ", ".join(words)


def _hero_line(game: Game, content: Content, hero: Figure) -> str:
    seat = f", seat {hero.seat}" if hero.seat is not None else ""
    name = hero.name + (SNEAKING if hero.sneaking else "")
    parts = [
        f"- {name} (id {hero.id}{seat}) at {cell_name(hero.cell)}: {hp_words(hero.hp, hero.max_hp, hero.down)}.",
        f"Holds {slots(content, hero.holds, True)}.",
        f"Wears {slots(content, hero.wears, False)}.",
    ]
    if hero.looks:
        parts.append(f"Looks: {hero.looks}.")
    casts = spells_line(game, content, hero)
    if casts:
        parts.append(casts)
    return " ".join(parts)


def spells_line(game: Game, content: Content, hero: Figure) -> str:
    """What the hero can cast now, by attack id, and its spell slots left: the DM names only these spells."""
    spells = [a for a in hero.attacks if a.spell]
    if not spells:
        return ""
    sheet = game.sheets.get(hero.id) or content.heroes.get(hero.id) or {}
    left = spellbook.slots_left(content, sheet)
    named = ", ".join(f"{a.id} ({'cantrip' if a.level == 0 else f'level {a.level}'})" for a in spells)
    slots = ", ".join(f"level {lv}: {n}" for lv, n in sorted(left.items())) or "none"
    return f"Can cast (attack id): {named}; spell slots left: {slots}."


def _keeps(fig: Figure) -> str:
    if fig.posted:
        return "posted (stays at its post)"
    if fig.follows == "party":
        return "follows the party"
    return "free"


def _figure_row(game: Game, zone: Zone, content: Content, fig: Figure, heroes: list[Figure]) -> str:
    distances = ", ".join(f"{h.name} {distance(fig.cell, h.cell)}" for h in heroes) or "no hero here"
    cells = [
        fig.id,
        fig.name,
        fig.kind,
        fig.side,
        cell_name(fig.cell),
        nearest_place(zone, fig.cell),
        distances,
        f"holds {slots(content, fig.holds, True)}",
        f"wears {slots(content, fig.wears, False)}",
        f"looks {fig.looks or 'as its kind'}",
        _keeps(fig),
        hp_words(fig.hp, fig.max_hp, fig.down),
    ]
    fact = spared.fact(content, fig)  # a person the act spares (game/rules/spared.py)
    if fact:
        cells.append(fact)
    voice = _voice_note(content, fig)
    if voice:
        cells.append(voice)
    cells += board_bonds.row_cells(game, content, fig)  # a mature act's bonds (game/dm/board_bonds.py)
    cells += _counted_stock(game, content, fig)
    return "- " + " | ".join(cells)


def _voice_note(content: Content, fig: Figure) -> str:
    person = content.act.people.get(fig.id)
    limit = getattr(person, "voice_of", "") if person is not None else ""
    if not limit:
        limit = str((content.kinds.get(fig.kind) or {}).get("voice_of") or "")
    if limit == "none":
        return "mute (no words)"
    if limit == "few":
        return "at most four words"
    return ""


def _counted_stock(game: Game, content: Content, fig: Figure) -> list[str]:
    """What is left of a person's counted stock (game/rules/stock.py); a plain stock adds nothing (as before)."""
    person = content.act.people.get(fig.id)
    if person is None or not person.stock_counts:
        return []
    return [f"hands out {stock.offered(game, content, person)}"]


def _ground_lines(game: Game, zone: Zone, content: Content) -> list[str]:
    seen = sight.seen(game, content)
    lying = [g for g in game.ground if g.zone == game.zone and g.cell in seen]
    if not lying:
        return ["Ground: nothing lies here."]
    lines = ["Ground (id | item | cell | place):"]
    for g in lying:
        name = content.items.get(g.item, {}).get("name", g.item)
        lines.append(f"- {g.id} | {name} | {cell_name(g.cell)} | {nearest_place(zone, g.cell)}")
    return lines


def _area_lines(zone: Zone, heroes: list[Figure], known: frozenset) -> list[str]:
    """The zone's own places the party has seen, each with its description and how far the nearest hero is."""
    places = [place for place in zone.places if tuple(place["at"]) in known]
    if not places:
        return []
    lines = ["Places of this zone the party has seen (name, cell, squares from the nearest hero: what is there):"]
    for place in places:
        at = tuple(place["at"])
        far = min((distance(at, h.cell) for h in heroes), default=None)
        how_far = f"{far} squares from the nearest hero" if far is not None else "no hero here"
        about = place.get("about", "") if far is not None and far <= TOLD_AREA else ""
        lines.append(f"- {place['name']} ({cell_name(at)}, {how_far}): {about}".rstrip(": "))
    return lines


def _place_lines(zone: Zone, content: Content, heroes: list[Figure], known: frozenset) -> list[str]:
    abouts = set_abouts(content)
    areas = {place["name"].lower() for place in zone.places}  # told above already
    near = [
        (name, cell, abouts.get(set_id, ""))
        for name, cell, set_id in thing_places(zone)
        if _near_any(cell, heroes) and name.lower() not in areas and cell in known
    ]
    if not near:
        return ["Named places near the party: none."]
    lines = ["Named places near the party:"]
    for name, cell, about in near:
        lines.append(f"- {name} ({cell_name(cell)}): {about}" if about else f"- {name} ({cell_name(cell)})")
    return lines


def _near_any(cell: Cell, heroes: list[Figure]) -> bool:
    return any(distance(cell, h.cell) <= NEAR_PARTY for h in heroes)


def exit_state(game: Game, exit_: Exit) -> str:
    if exit_.closed:
        return f"closed: {exit_.closed}"
    if exit_.zone not in game.zones_open:
        return "closed: that way is not open yet."
    return "open"


def _exit_lines(game: Game, zone: Zone, known: frozenset | None = None) -> list[str]:
    """One line an exit the party has seen, its squares together (a wide road out is one exit)."""
    ways = {cell: e for cell, e in zone.exits.items() if known is None or cell in known}
    if not ways:
        return ["Exits: none seen yet."]
    first: dict[str, Exit] = {}
    cells: dict[str, list[str]] = {}
    for cell, exit_ in ways.items():
        first.setdefault(exit_.label, exit_)
        cells.setdefault(exit_.label, []).append(cell_name(cell))
    lines = ["Exits:"]
    for label, exit_ in first.items():
        lines.append(f"- {label} ({', '.join(cells[label])}): {exit_state(game, exit_)}")
    return lines


def fight_lines(game: Game) -> list[str]:
    fight = game.fight
    if fight is None:
        return ["No fight: nobody has turns."]
    names = [game.figures[i].name if i in game.figures else i for i in fight.order]
    current = game.figures.get(fight.current)
    who = current.name if current else fight.current
    return [
        f"FIGHT: round {fight.round}. Order: {', '.join(names)}.",
        f"Now: {who}'s turn ({fight.current}); action used: {'yes' if fight.action_used else 'no'}; "
        f"movement left: {fight.move_left} squares.",
    ]


def board_text(game: Game, content: Content) -> str:
    zone = content.zones[game.zone]
    shown = sight.in_sight(game, content)
    known = sight.known(game, content)
    here = [f for f in game.here() if f.id in shown]
    heroes = [f for f in here if f.side == "hero"]
    others = [f for f in here if f.side != "hero"]
    lines = [HEADER, f"Zone: {zone.name}"]
    if zone.about:
        lines.append(f"About: {zone.about}")
    lines += _area_lines(zone, heroes, known)
    lines.append("Heroes:")
    lines += [_hero_line(game, content, h) for h in heroes] or ["- none"]
    lines.append(
        "Others in sight (id | name | kind | side | cell | place | squares from each hero | holds | wears | looks "
        "| keeps | hurt):"
    )
    lines += [_figure_row(game, zone, content, f, heroes) for f in others] or ["- nobody in sight"]
    lines += board_bonds.jealousy(game, content, others)
    lines += gone_lines(game, content)
    lines += _ground_lines(game, zone, content)
    lines += _place_lines(zone, content, heroes, known)
    lines += _exit_lines(game, zone, known)
    lines += fight_lines(game)
    lines.append(OUT_OF_SIGHT)
    lines.append(ONLY_THESE)
    return "\n".join(lines)
