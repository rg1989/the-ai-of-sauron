"""The writers of `python -m game.content new world|act` (game/content/__main__.py): a new campaign to fill in.

    new_world(content_dir, id, act=None, zone=None) -> path of world.json
        content/worlds/<id>/: a world.json like the first world's, with its SRD credits block copied; one act
        (`act`, default "<id>-act-1") with every key an act has; one start zone (`zone`, default "<id>-start")
        written by the zone writer (game/content/writers.py new_zone). The world's folder may be there already
        (the lead writes its casting.json and pictures.json first): it is used while it holds no world.json, and
        every file in it is kept; an act file of that name already in it is refused, never written over
    new_act(content_dir, id, world=None) -> path of the act file
        an act of the world (default: the first world), listed last in its world.json, that starts in the start
        zone of the world's first act

The texts a writer cannot know are left empty, and the content check names each of them (game/content/check.py
act_texts), so after `new world` the check lists only what is left to fill in. An act id is unique over all worlds
and a world id over the worlds: one that exists is refused with a ValueError.
"""

from pathlib import Path

from game.content.load import every_campaign, first_world
from game.content.writers import act_path, new_zone, read, title, write


def new_world(content_dir: Path, new_id: str, act: str | None = None, zone: str | None = None) -> Path:
    world_dir = content_dir / "worlds" / new_id
    if (world_dir / "world.json").exists():
        raise ValueError(f"There is a world {new_id} already.")
    act_id = act or f"{new_id}-act-1"
    _refuse_taken_act(content_dir, act_id)
    if (world_dir / "acts" / f"{act_id}.json").exists():
        raise ValueError(f"There is an act file {world_dir / 'acts' / f'{act_id}.json'} already: it is kept.")
    zone_id = zone or f"{new_id}-start"
    if list((content_dir / "worlds").glob(f"*/zones/{zone_id}.json")):
        raise ValueError(f"There is a zone {zone_id} already.")
    first = read(content_dir / "worlds" / first_world(content_dir) / "world.json")
    world = {
        "id": new_id,
        "name": title(new_id).title(),
        "about": "",
        "acts": [act_id],
        "narrator": dict(first.get("narrator") or {"voice": "narrator"}),
        "credits": dict(first.get("credits") or {}),
    }
    write(world_dir / "world.json", world)
    write(world_dir / "acts" / f"{act_id}.json", starter_act(act_id, []))
    new_zone(content_dir, zone_id, new_id, act_id)
    return world_dir / "world.json"


def new_act(content_dir: Path, new_id: str, world: str | None = None) -> Path:
    _refuse_taken_act(content_dir, new_id)
    first_act = act_path(content_dir, world or first_world(content_dir))
    world_file = first_act.parent.parent / "world.json"
    starts = [dict(z) for z in read(first_act)["zones"] if z.get("start")]
    path = first_act.parent / f"{new_id}.json"
    write(path, starter_act(new_id, starts))
    data = read(world_file)
    data["acts"].append(new_id)
    write(world_file, data)
    return path


def _refuse_taken_act(content_dir: Path, act_id: str) -> None:
    if any(act == act_id for _, act in every_campaign(content_dir)):
        raise ValueError(f"There is an act {act_id} already: an act id is unique over all worlds.")


def starter_act(act_id: str, zones: list[dict]) -> dict:
    """Every key of an act (docs/contracts.md section 1.2): its name from its id, the texts empty to write."""
    return {
        "id": act_id,
        "name": title(act_id).title(),
        "overview": "",
        "tone": "",
        "cover": "",
        "intensity": "gentle",
        "prologue": "",
        "opening": "",
        "house_rules": [],
        "public_facts": [],
        "zones": zones,
        "levels": [],
        "companion": None,
        "people": [],
        "quests": [],
        "cutscenes": [],
        "ready_heroes": [],
    }
