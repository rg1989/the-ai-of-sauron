"""A kind's worlds (package G1, rule 3): a kind of catalog/kinds.json may say `"worlds": ["<world id>", ...]`, the
worlds it belongs to (game/content/load.py of_world); without it the kind belongs to every world. The check reads
the catalogue file itself, because a campaign's content holds only its own world's kinds.

    problems(content) -> list[str]
        - a `worlds` that is no list of world ids, or names a world that is no folder of content/worlds/
        - a person of the act whose kind belongs to other worlds only
"""

from pathlib import Path

from game.content.load import ContentError, read_json, worlds
from game.content.model import Content


def problems(content: Content) -> list[str]:
    root = Path(content.root)
    try:
        kinds = read_json(root / "catalog" / "kinds.json")
    except ContentError as bad:
        return [str(bad)]
    known = set(worlds(root))
    out = []
    for key, kind in kinds.items():
        out += _worlds_problems(key, kind.get("worlds"), known)
    return out + _people_problems(content, kinds)


def _worlds_problems(key: str, named, known: set[str]) -> list[str]:
    if named is None:
        return []
    if not isinstance(named, list) or not named or not all(isinstance(w, str) for w in named):
        return [f"kind {key}: worlds is a list of world ids (folders of content/worlds/), not {named!r}"]
    return [f"kind {key}: worlds names {w}, which is no world of content/worlds/" for w in named if w not in known]


def _people_problems(content: Content, kinds: dict) -> list[str]:
    world = content.world.get("id", "")
    out = []
    for person in content.act.people.values():
        if person.kind in kinds and person.kind not in content.kinds:
            others = ", ".join(kinds[person.kind].get("worlds") or [])
            out.append(f"{person.id}: kind {person.kind} belongs to the worlds {others}, not to {world}")
    return out
