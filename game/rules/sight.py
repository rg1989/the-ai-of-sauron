"""Sight and the fog of war (docs/SPEC.md section 8a). Pure reads of the Game and the Content, except remember().

A square is seen when an eye of the party (a standing hero, or a figure that follows the party) has it within the
zone's light radius (`light`, in squares, as the crow flies) and in a clear line: walls, shut doors, windows and tall
sets block the line, an open door does not (game/rules/grid.py line_of_sight; a wall in view is itself seen, and a
tall set seen at one square is seen whole). At dusk and at night a square lit by a lamp, candles or a glowing set
(the zone's `lights`) is seen by an eye with a clear line to it up to LIT_EXTRA squares past the eye's own light,
as a virtual tabletop treats light apart from a character's own sight (owner, 2026-11-22). A
square is known once it was seen: the game keeps that per zone (Game.known, saved). A figure is in sight when it
stands on a seen square; heroes and followers are always in sight. A figure inside a roofed building that no hero
stands in is not in sight, even through its open door: the board keeps that building's roof on, so it would show as a
ghost on the roof (play-2 finding 8), and its words would carry to nobody.

    eyes(game) -> [cells]                       the party's eyes on its zone
    seen(game, content) -> frozenset            the squares the party sees now
    known(game, content) -> frozenset           seen at some time (what is kept, and what is seen now)
    remember(game, content)                     keep what is seen now in Game.known
    fog(game, content) -> {"seen", "known"}     the snapshot's map.fog: hex, one bit a square, row by row, the first
                                                square in the highest bit of the first byte
    in_sight(game, content) -> {figure ids}     who the party sees on its zone (the snapshot sends only these)
    sees(zone, eye, cell, radius, doors) -> bool    one eye sees one square
    hex_of(cells, W, H), cells_of(hex, W, H)
"""

import threading

from game.content.model import Content, Zone
from game.rules.board import open_doors, standing
from game.rules.grid import line_of_sight
from game.state.model import Figure, Game

Cell = tuple[int, int]

_CACHE_LOCK = threading.Lock()
LIT_EXTRA = 3  # an eye sees a lit square this many squares past its own light (owner: not across the map)
_CACHE: dict = {}  # (zone id, eyes, radius, open doors) -> the squares seen; zones never change in play
CACHE_KEEP = 256


def within(eye: Cell, cell: Cell, radius: int) -> bool:
    """`cell` lies within `radius` squares of `eye`, as the crow flies (the board draws the same circle)."""
    dx, dy = cell[0] - eye[0], cell[1] - eye[1]
    return dx * dx + dy * dy <= radius * radius


def sees(zone: Zone, eye: Cell, cell: Cell, radius: int, doors=frozenset()) -> bool:
    return within(eye, cell, radius) and line_of_sight(zone, eye, cell, doors)


def sight_of(zone: Zone, eye: Cell, radius: int, doors=frozenset()) -> frozenset:
    """The squares one eye sees."""
    if not zone.on_map(eye):
        return frozenset()
    x0, y0 = eye
    found = set()
    for y in range(max(0, y0 - radius), min(zone.height, y0 + radius + 1)):
        for x in range(max(0, x0 - radius), min(zone.width, x0 + radius + 1)):
            if sees(zone, eye, (x, y), radius, doors):
                found.add((x, y))
    return frozenset(found)


def whole_things(zone: Zone, found: frozenset) -> frozenset:
    """A tall set seen at one of its squares is seen whole (the squares of one thing touch, 4 ways): the far half
    and the roof of a well seen from the north must not stand dark under the fog."""
    grown = set(found)
    edge = [c for c in found if c in zone.hides]
    while edge:
        x, y = edge.pop()
        for near in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if near in zone.hides and near not in grown:
                grown.add(near)
                edge.append(near)
    return frozenset(grown)


def is_eye(fig: Figure) -> bool:
    return standing(fig) and (fig.side == "hero" or fig.follows == "party")


def party_member(fig: Figure) -> bool:
    """Heroes and the figures that follow the party are always in sight (a hero who is down too)."""
    return fig.side == "hero" or fig.follows == "party"


def eyes(game: Game) -> list[Cell]:
    here = [f for f in game.figures.values() if f.zone == game.zone and f.status == "here"]
    return sorted({f.cell for f in here if is_eye(f)}, key=lambda c: (c[1], c[0]))


def seen(game: Game, content: Content) -> frozenset:
    zone = content.zones.get(game.zone)
    if zone is None:
        return frozenset()
    doors = open_doors(game, zone.id)
    eye_cells = tuple(eyes(game))
    key = (zone.id, id(zone), zone.rows, zone.lights, eye_cells, zone.light, doors)  # an id is used again
    with _CACHE_LOCK:
        found = _CACHE.get(key)
    if found is None:
        found = frozenset().union(*(sight_of(zone, eye, zone.light, doors) for eye in eye_cells))
        found = whole_things(zone, found | lit_seen(zone, eye_cells, doors))
        with _CACHE_LOCK:
            if len(_CACHE) >= CACHE_KEEP:
                _CACHE.clear()
            _CACHE[key] = found
    return found


def lit_seen(zone: Zone, eye_cells, doors=frozenset()) -> frozenset:
    """The squares a light of the zone lights (within its reach, in its own clear line) that an eye has a clear line
    to within the zone's light and LIT_EXTRA squares more: a lamp a little past the dark is seen, and whoever stands
    in its light; one farther off is not (owner, 2026-11-22: a lord 17 squares off showed under a lamp)."""
    far = zone.light + LIT_EXTRA
    eye_cells = [eye for eye in eye_cells if zone.on_map(eye)]
    out = set()
    for source, reach in zone.lights:
        x0, y0 = source
        for y in range(y0 - reach, y0 + reach + 1):
            for x in range(x0 - reach, x0 + reach + 1):
                square = (x, y)
                if square in out or not zone.on_map(square) or not within(source, square, reach):
                    continue
                if not line_of_sight(zone, source, square, doors):
                    continue
                if any(within(eye, square, far) and line_of_sight(zone, eye, square, doors) for eye in eye_cells):
                    out.add(square)
    return frozenset(out)


def known(game: Game, content: Content) -> frozenset:
    zone = content.zones.get(game.zone)
    if zone is None:
        return frozenset()
    kept = cells_of(game.known.get(game.zone, ""), zone.width, zone.height)
    return kept | seen(game, content)


def remember(game: Game, content: Content) -> None:
    zone = content.zones.get(game.zone)
    if zone is None or game.phase != "play":
        return
    game.known[game.zone] = hex_of(known(game, content), zone.width, zone.height)


def fog(game: Game, content: Content) -> dict | None:
    zone = content.zones.get(game.zone)
    if zone is None:
        return None
    W, H = zone.width, zone.height
    return {"seen": hex_of(seen(game, content), W, H), "known": hex_of(known(game, content), W, H)}


def in_sight(game: Game, content: Content) -> set[str]:
    squares = seen(game, content)
    here = [f for f in game.figures.values() if f.zone == game.zone and f.status == "here"]
    shut = shut_cells(game, content)
    return {f.id for f in here if party_member(f) or (f.cell in squares and f.cell not in shut)}


def shut_cells(game: Game, content: Content) -> frozenset:
    """The squares of the roofed buildings of the zone that no hero stands in (the board's roof is on)."""
    zone = content.zones.get(game.zone)
    if zone is None:
        return frozenset()
    heroes = [f.cell for f in game.figures.values() if f.zone == game.zone and f.side == "hero" and f.status == "here"]
    shut = [b.cells for b in zone.buildings if b.roofed and not any(c in b.cells for c in heroes)]
    return frozenset().union(*shut)


def hex_of(cells, W: int, H: int) -> str:
    bits = bytearray((W * H + 7) // 8)
    for x, y in cells:
        if 0 <= x < W and 0 <= y < H:
            i = y * W + x
            bits[i >> 3] |= 0x80 >> (i & 7)
    return bits.hex()


def cells_of(text: str, W: int, H: int) -> frozenset:
    try:
        bits = bytes.fromhex(text or "")
    except ValueError:
        return frozenset()
    found = set()
    for i in range(min(W * H, len(bits) * 8)):
        if bits[i >> 3] & (0x80 >> (i & 7)):
            found.add((i % W, i // W))
    return frozenset(found)
