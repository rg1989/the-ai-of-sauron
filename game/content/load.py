"""Load content/ into frozen dataclasses (game/content/model.py, docs/contracts.md section 1).

    load(root, world=None, act=None) -> Content
    every_campaign(root) -> [(world, act)]   every campaign: the worlds by folder name, each world's acts in order

`root` is the content folder. A campaign is one act; its id is the act's id, unique over all worlds
(game/content/library.py refuses a duplicate). `world` defaults to the world whose acts name `act`, else the first
world folder in content/worlds/ (one with a world.json); `act` to that world's first act. The act is loaded with the
zones it lists as built, the catalogues, the ready heroes' sheets and the rules (content/rules/): the catalogues,
rules, kit and heroes are shared by every world, but a kind or an item that names its `worlds` belongs only to those
(its campaign's content holds only the kinds and items of its world: of_world). Cell names become squares: a
person's `cell`, a flee rule's `to`, `exit` and `then.cell`, a cutscene's `stage[].cell` and `after[].walk`. A
person's numbers are its kind's with its own `stats` on top, and its `looks` is its model's unless it gives its own.
A missing or broken file, or a bad cell name, raises ContentError naming it. Whether everything a file names exists
is game/content/check.py's job.
"""

import json
from pathlib import Path

from game.content.buildings import load_roofs
from game.content.model import Act, Content, Cutscene, Person
from game.content.setpieces import load_sets
from game.content.variants import resolve as resolve_variants
from game.content.zones import build_zone
from game.rules.grid import parse_cell

CATALOGUES = ("figures", "kinds", "items", "skins", "voices")
RULES = ("classes", "species", "backgrounds", "feats", "combat", "spells")  # content/rules/<name>.json (the SRD 5.2.1)


class ContentError(Exception):
    """A content file is missing, is not JSON, or holds something the loader cannot read."""


def read_json(path: Path):
    try:
        with open(path) as f:
            return json.load(f)
    except FileNotFoundError as missing:
        raise ContentError(f"missing file: {path}") from missing
    except json.JSONDecodeError as broken:
        raise ContentError(f"{path}: not JSON ({broken})") from broken


def load(root, world: str | None = None, act: str | None = None) -> Content:
    """The whole content of one campaign: its act, its built zones, the catalogues and the ready heroes."""
    root = Path(root)
    world_dir = root / "worlds" / (world or world_of(root, act))
    world_data = read_json(world_dir / "world.json")
    catalogues = {name: read_json(root / "catalog" / f"{name}.json") for name in CATALOGUES}
    catalogues["figures"] = resolve_variants(catalogues["figures"])  # a variant of a model: game/content/variants.py
    catalogues["kinds"] = of_world(catalogues["kinds"], world_dir.name)
    catalogues["items"] = of_world(catalogues["items"], world_dir.name)  # the heroes' gear names no worlds
    act_data = read_json(world_dir / "acts" / f"{act_of(world_data, act)}.json")
    act = _guarded(act_data["id"], lambda: build_act(act_data, catalogues["kinds"], catalogues["figures"]))
    sets = load_sets(root / "kit" / "sets")
    roofs = load_roofs(root / "kit" / "recipes")
    zones = {}
    for entry in act_data["zones"]:
        if entry.get("built", True):
            zone_data = read_json(world_dir / "zones" / f"{entry['zone']}.json")
            zones[entry["zone"]] = _guarded(entry["zone"], lambda data=zone_data: build_zone(data, sets, roofs))
    heroes = {hero: read_json(root / "heroes" / f"{hero}.json") for hero in act.ready_heroes}
    return Content(
        root=str(root), world=world_data, act=act, zones=zones, heroes=heroes, rules=load_rules(root), **catalogues
    )


def of_world(entries: dict, world: str) -> dict:
    """The kinds (or items) that belong to `world`: those whose `worlds` names it, and every one that names no worlds
    (a `worlds` that is no list counts as none: game/content/check_kinds.py and check_item_worlds.py refuse it)."""
    return {key: entry for key, entry in entries.items() if belongs(entry, world)}


def belongs(entry: dict, world: str) -> bool:
    worlds = entry.get("worlds")
    return not isinstance(worlds, list) or world in worlds


def load_rules(root: Path) -> dict:
    """The SRD data of content/rules/, each file by its name; {} when the folder is not there (a made-up tree)."""
    folder = root / "rules"
    if not folder.is_dir():
        return {}
    return {name: read_json(folder / f"{name}.json") for name in RULES}


def worlds(root: Path) -> list[str]:
    """Every world folder of content/worlds/ that has a world.json, by name."""
    return sorted(path.name for path in (Path(root) / "worlds").glob("*") if (path / "world.json").is_file())


def first_world(root: Path) -> str:
    folders = worlds(root)
    if not folders:
        raise ContentError(f"no world in {Path(root) / 'worlds'}")
    return folders[0]


def every_campaign(root) -> list[tuple[str, str]]:
    """Each (world, act) of the content: the worlds by folder name, each world's acts in the order it lists them."""
    out = []
    for world in worlds(root):
        data = read_json(Path(root) / "worlds" / world / "world.json")
        out += [(world, act) for act in data.get("acts", [])]
    return out


def world_of(root: Path, act: str | None) -> str:
    """The world whose acts name `act` (the first such), else the first world."""
    if act is not None:
        for world, named in every_campaign(root):
            if named == act:
                return world
    return first_world(root)


def act_of(world_data: dict, act: str | None) -> str:
    """`act` when the world lists it, else the world's first act."""
    acts = world_data.get("acts") or []
    if act is None and acts:
        return acts[0]
    if act not in acts:
        raise ContentError(f"world {world_data.get('id')}: it has no act {act} (its acts: {', '.join(acts)})")
    return act


def _guarded(what: str, build):
    """Run a builder; a bad cell name or a missing key becomes a ContentError that names what was being built."""
    try:
        return build()
    except (ValueError, KeyError, TypeError) as bad:
        raise ContentError(f"{what}: {bad}") from bad


def build_act(data: dict, kinds: dict, figures: dict) -> Act:
    people = {}
    for entry in data["people"]:
        people[entry["id"]] = _guarded(entry["id"], lambda entry=entry: build_person(entry, kinds, figures))
    return Act(
        id=data["id"],
        name=data["name"],
        overview=data["overview"],
        tone=data["tone"],
        intensity=data["intensity"],
        prologue=data["prologue"],
        opening=data["opening"],
        house_rules=tuple(data["house_rules"]),
        public_facts=tuple(data["public_facts"]),
        zones=tuple(data["zones"]),
        people=people,
        companion=data.get("companion"),
        quests=tuple(data.get("quests", [])),
        cutscenes=tuple(
            _guarded(scene["id"], lambda scene=scene: build_cutscene(scene)) for scene in data["cutscenes"]
        ),
        ready_heroes=tuple(data["ready_heroes"]),
        levels=tuple(data.get("levels", [])),
        intro=dict(data.get("intro") or {}),
        cover=data.get("cover", ""),
        defeat=data.get("defeat", "catch"),
        refuge=dict(data["refuge"]) if isinstance(data.get("refuge"), dict) else data.get("refuge"),
        role=data.get("role"),
        rating=data.get("rating", ""),
        mature=tuple(data["mature"]) if isinstance(data.get("mature"), list) else data.get("mature", ()),
        brief=data.get("brief", ""),
        patience=dict(data["patience"]) if isinstance(data.get("patience"), dict) else data.get("patience"),
        style=dict(data["style"]) if isinstance(data.get("style"), dict) else data.get("style"),
    )


SIGHT = 4  # squares a hostile sees within when its entry gives no "sight" (docs/SPEC.md section 8a)
FACING = 180  # a placed figure faces south when its entry gives no "facing"
CONE = 180  # degrees a figure sees across when neither its entry nor its kind gives a "cone"


def build_person(data: dict, kinds: dict, figures: dict) -> Person:
    kind = kinds.get(data["kind"], {})
    model = data.get("model") or kind.get("model", "")
    return Person(
        id=data["id"],
        name=data["name"],
        kind=data["kind"],
        model=model,
        zone=data["zone"],
        cell=parse_cell(data["cell"]),
        side=data["side"],
        voice=data.get("voice") or kind.get("voice", ""),
        stats={**kind.get("stats", {}), **data.get("stats", {})},
        group=data.get("group"),
        posted=bool(data.get("posted", False)),
        talks=bool(data.get("talks", True)),
        sight=int(data.get("sight", kind.get("sight", SIGHT))),
        facing=int(data.get("facing", FACING)) % 360,
        cone=int(data.get("cone", kind.get("cone", CONE))),
        blindsight=int(kind.get("blindsight", 0)),
        holds=dict(data.get("holds", {})),
        wears=dict(data.get("wears", {})),
        looks=data.get("looks") or figures.get(model, {}).get("looks", ""),
        persona=data.get("persona", ""),
        knows=tuple(data.get("knows", [])),
        secrets=tuple(data.get("secrets", [])),
        ways=dict(data.get("ways", {})),
        flees=build_flees(data["flees"]) if data.get("flees") else None,
        follows=data.get("follows"),
        stock=tuple(build_stock(data)),
        stock_counts={item: count for item, count in build_stock(data).items() if count},
        life=build_life(data),
        chats=build_chats(data),
        brushoffs=tuple(data.get("brushoffs", [])),
        snubbed=tuple(data.get("snubbed", [])),
        spared=data.get("spared", ""),
        boss=bool(data.get("boss", False)),
        moves=build_moves(data),
        gone=dict(data["gone"]) if isinstance(data.get("gone"), dict) else data.get("gone", {}),
        romance=dict(data["romance"]) if isinstance(data.get("romance"), dict) else data.get("romance"),
        voice_of=data.get("voice_of") or kind.get("voice_of", ""),
    )


def build_stock(data: dict) -> dict:
    """A person's stock: item id -> its count, None for a plain id (as many as wanted: game/rules/stock.py)."""
    out = {}
    for entry in data.get("stock", []):
        if isinstance(entry, str):
            out[entry] = None
        elif isinstance(entry, dict) and isinstance(entry.get("count"), int) and entry["count"] >= 1:
            out[str(entry["item"])] = entry["count"]
        else:
            raise ValueError(f"a stock entry is an item id or {{item, count}} with a count of 1 or more: {entry!r}")
    return out


def build_life(data: dict) -> tuple[dict, ...] | None:
    """No `life` key: None (the default idle life); a list: its activities (game/content/check_life.py checks them)."""
    if "life" not in data:
        return None
    if not isinstance(data["life"], list):
        raise ValueError("life is a list of activities")
    return tuple(dict(entry) if isinstance(entry, dict) else entry for entry in data["life"])


def build_chats(data: dict) -> tuple[dict, ...]:
    """The written exchanges a person may start (docs/decisions.md 2a; game/content/check_chats.py checks them)."""
    chats = data.get("chats", [])
    if not isinstance(chats, list):
        raise ValueError("chats is a list of exchanges")
    return tuple(dict(entry) if isinstance(entry, dict) else entry for entry in chats)


def build_moves(data: dict) -> tuple[dict, ...]:
    """A person's story moves with squares: ({"when", "zone", "cell"}, ...) (game/content/check_moves.py)."""
    moves = data.get("moves", [])
    if not isinstance(moves, list):
        raise ValueError("moves is a list of {when, zone, cell}")
    return tuple(
        {**entry, "cell": parse_cell(entry["cell"])} if isinstance(entry, dict) and "cell" in entry else entry
        for entry in moves
    )


def build_flees(data: dict) -> dict:
    """A flee rule with squares: {"when", "to", "exit", "then": {"zone", "cell"}}."""
    then = data["then"]
    return {
        "when": data["when"],
        "to": parse_cell(data["to"]),
        "exit": parse_cell(data["exit"]),
        "then": {"zone": then["zone"], "cell": parse_cell(then["cell"])},
    }


def build_cutscene(data: dict) -> Cutscene:
    return Cutscene(
        id=data["id"],
        title=data["title"],
        when=dict(data["when"]),
        backdrop=data["backdrop"],
        lines=tuple(dict(line) for line in data["lines"]),
        beat=data.get("beat", ""),
        stage=tuple({**step, "cell": parse_cell(step["cell"])} for step in data.get("stage", [])),
        after=tuple({**step, "walk": parse_cell(step["walk"])} for step in data.get("after", [])),
        music=dict(data.get("music") or {}),
    )
