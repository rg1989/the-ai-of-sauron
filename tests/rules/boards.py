"""Tiny boards for the rules tests: zones from row strings, figures, a game, the content around them.

Row strings use one character per square, as the zone files do: `.` grass, `#` wall, `+` door, `~` mud (rough),
`>` stairs, `T` tree, `w` window, `t` table.
"""

from game.content.model import Act, Content, Door, Exit, Person, Zone
from game.rules.grid import parse_cell
from game.state.model import Attack, Figure, Game, Held, Seat

LEGEND = {
    ".": "grass",
    "#": "wall",
    "+": "door",
    "~": "mud",
    ">": "stairs",
    "T": "tree",
    "w": "window",
    "t": "table",
}


def cell(name: str) -> tuple[int, int]:
    return parse_cell(name)


def zone(rows, zone_id="yard", doors=(), exits=None, under_sets=(), blocked=(), hides=()) -> Zone:
    """A zone from row strings. `doors`: Door objects; `exits`: {cell name: Exit}; set squares as cell names."""
    return Zone(
        id=zone_id,
        name=zone_id.title(),
        width=len(rows[0]),
        height=len(rows),
        rows=tuple(rows),
        legend=LEGEND,
        doors=tuple(doors),
        exits={cell(k): v for k, v in (exits or {}).items()},
        blocked=frozenset(cell(c) for c in blocked),
        hides=frozenset(cell(c) for c in hides),
        under_sets=frozenset(cell(c) for c in under_sets),
    )


def door(name: str, *cells: str, lock: int = 0) -> Door:
    return Door(cells=tuple(cell(c) for c in cells), name=name, lock=lock)


def way(to_zone: str, label: str = "", arrive: str | None = None, closed: str | None = None, at: str = "A1") -> Exit:
    return Exit(
        cell=cell(at),
        label=label or to_zone.title(),
        zone=to_zone,
        arrive=cell(arrive) if arrive else None,
        closed=closed,
    )


CLAWS = Attack(id="claws", name="claws", to_hit=4, damage="1d4+2", reach=1, use="claws")
BOW = Attack(id="shortbow", name="shortbow", to_hit=5, damage="1d6+3", range=16, kind="ranged", use="bow")
STAFF = Attack(id="staff", name="quarterstaff", to_hit=5, damage="1d8+3", use="staff")


def figure(fid: str, at: str, side: str = "hero", zone_id: str = "yard", **kw) -> Figure:
    """A figure on a square (a cell name). Heroes get a staff, everyone else claws, unless `attacks` is given."""
    defaults = {
        "name": fid.title(),
        "kind": "hero" if side == "hero" else "kobold",
        "model": f"test/{fid}",
        "hp": 10,
        "max_hp": 10,
        "ac": 12,
        "speed": 6,
        "attacks": [STAFF] if side == "hero" else [CLAWS],
    }
    defaults.update(kw)
    return Figure(id=fid, zone=zone_id, cell=cell(at), side=side, **defaults)


def pies(right: bool = True, left: bool = True) -> dict:
    held = {}
    if right:
        held["right"] = Held("pie", "pie-berry")
    if left:
        held["left"] = Held("pie")
    return held


def game(figures, zone_id="yard", zones_open=None, seats=None) -> Game:
    heroes = [f for f in figures if f.side == "hero"]
    for n, hero in enumerate(heroes, start=1):
        hero.seat = n
    return Game(
        id="g-test",
        world="dappled-downs",
        act="runaway-bestiary",
        zone=zone_id,
        phase="play",
        zones_open=list(zones_open or [zone_id]),
        seats=seats if seats is not None else [Seat(id=h.seat, hero=h.id, owner="host") for h in heroes],
        figures={f.id: f for f in figures},
    )


def person(pid: str, at: str, zone_id: str = "yard", flees: dict | None = None, group: str | None = None) -> Person:
    return Person(
        id=pid,
        name=pid.title(),
        kind="kobold",
        model=f"test/{pid}",
        zone=zone_id,
        cell=cell(at),
        side="foe",
        voice=pid,
        stats={},
        group=group,
        flees=flees,
    )


def content(*zones: Zone, people=(), kinds=None, items=None) -> Content:
    act = Act(
        id="runaway-bestiary",
        name="The Runaway Bestiary",
        overview="",
        tone="",
        intensity="gentle",
        prologue="",
        opening="",
        house_rules=(),
        public_facts=(),
        zones=tuple({"zone": z.id, "opens": "start"} for z in zones),
        people={p.id: p for p in people},
        companion=None,
        quests=(),
        cutscenes=(),
        ready_heroes=(),
    )
    return Content(
        root="",
        world={},
        act=act,
        zones={z.id: z for z in zones},
        figures={},
        kinds=kinds if kinds is not None else {"kobold": {"name": "kobold", "traits": ["pack tactics"]}},
        items=items if items is not None else {"pie": {"name": "pie", "skin": "pie-berry"}},
        skins={},
        voices={},
        heroes={},
    )


class Dice:
    """An rng whose randint gives the listed numbers in order (and fails loudly when they run out)."""

    def __init__(self, *rolls: int):
        self.rolls = list(rolls)

    def randint(self, low: int, high: int) -> int:
        value = self.rolls.pop(0)
        assert low <= value <= high, f"die {value} outside {low}..{high}"
        return value
