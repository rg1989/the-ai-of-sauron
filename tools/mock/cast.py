"""The mock's hand-written people: the eleven ready heroes and the figures of the scripted scene."""

READY = [
    ("roman", "Roman", "Half-elf", "Wizard"),
    ("nina", "Nina", "Elf", "Bard"),
    ("dottie-ironmuffin", "Dottie Ironmuffin", "Dwarf", "Fighter"),
    ("tansy-tumbletoe", "Tansy Tumbletoe", "Halfling", "Rogue"),
    ("ozzie-puddlegum", "Ozzie Puddlegum", "Gnome", "Wizard"),
    ("sister-marigold-sunbeam", "Sister Marigold Sunbeam", "Human", "Cleric"),
    ("krug-fernhollow", "Krug Fernhollow", "Half-orc", "Ranger"),
    ("vex-brimbuckle", "Vex Brimbuckle", "Tiefling", "Paladin"),
    ("rue-cinderwhistle", "Rue Cinderwhistle", "Tiefling", "Bard"),
    ("pyrrick-kettlescale", "Pyrrick Kettlescale", "Dragonborn", "Wizard"),
    ("nettle-quickpocket", "Nettle Quickpocket", "Goblin", "Rogue"),
]

HERO_HOLDS = {
    "roman": {"right": {"item": "quarterstaff", "skin": "staff-wizard"}},
    "nina": {"right": {"item": "dagger", "skin": "dagger-bard"}},
    "dottie-ironmuffin": {"right": {"item": "mace", "skin": "mace-cleric"}, "left": {"item": "shield"}},
}

START_CELLS = [[8, 10], [9, 10], [10, 10], [8, 11], [9, 11], [10, 11]]


def figure(fid: str, name: str, zone: str, cell, side: str, **extra) -> dict:
    base = {
        "id": fid,
        "name": name,
        "kind": extra.pop("kind", "person"),
        "model": f"runaway-bestiary/{fid}",
        "zone": zone,
        "cell": list(cell),
        "facing": 180,
        "side": side,
        "hp": 6,
        "max_hp": 6,
        "ac": 12,
        "speed": 6,
        "holds": {},
        "wears": {},
        "status": "here",
        "seat": None,
        "follows": None,
        "posted": False,
    }
    base.update(extra)
    return base


def hero(hero_id: str, seat_id: int, index: int) -> dict:
    name = next(r[1] for r in READY if r[0] == hero_id)
    first = name.split(" ")[0] if not name.startswith("Sister") else "Marigold"
    return figure(
        hero_id,
        first,
        "thimblewick",
        START_CELLS[index % len(START_CELLS)],
        "hero",
        kind="hero",
        hp=9 + index,
        max_hp=9 + index,
        ac=13,
        speed=6,
        seat=seat_id,
        holds=HERO_HOLDS.get(hero_id, {}),
    )


def scene_people() -> list[dict]:
    pie = {"item": "pie", "skin": "pie-berry"}
    return [
        figure("folio", "Folio", "thimblewick", [11, 10], "friend", kind="book", follows="party", hp=10, max_hp=10),
        figure("professor-barnaby-quillfeather", "Professor Quillfeather", "thimblewick", [12, 11], "friend"),
        figure(
            "nib",
            "Nib",
            "thimblewick",
            [10, 22],
            "foe",
            kind="kobold",
            hp=5,
            max_hp=5,
            holds={"right": dict(pie), "left": dict(pie)},
        ),
        figure(
            "gorp", "Gorp", "thimblewick", [12, 23], "foe", kind="kobold", hp=5, max_hp=5, holds={"right": dict(pie)}
        ),
        figure("maple-crumbsworth", "Maple Crumbsworth", "thimblewick", [20, 27], "friend"),
        figure("snikk", "Snikk", "underburrow", [11, 12], "neutral", kind="kobold", posted=True),
        figure("fizzwick", "Fizzwick", "underburrow", [13, 12], "neutral", kind="kobold", posted=True),
    ]
