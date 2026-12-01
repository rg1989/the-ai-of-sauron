"""Every campaign of the content (docs/SPEC.md section 3): one Content a campaign, each checked, for the server and
the content tools.

    load_all(root) -> ({campaign id: Content}, [problem])   in the story selector's order (load.every_campaign)
    check_all(contents, art_root, voices_file=None) -> [problem]

A campaign's id is its act's id. A campaign that cannot be loaded is a problem that names it ("vigil: missing file
..."), and the others still load. An act id in two worlds is a problem (the first world's act is kept), and so is a
zone id in two worlds: the kit index names a zone's ground painting by its id alone. check_all runs the content
check (game/content/check.py) on each campaign and names the campaign on each line; with more than one campaign, a
problem found in every one of them (a shared catalogue's) is listed once, as "every campaign: ...".
"""

from collections.abc import Mapping
from pathlib import Path

from game.content.check import check
from game.content.load import ContentError, every_campaign, load
from game.content.model import Content

EVERY = "every campaign"


def load_all(root) -> tuple[dict[str, Content], list[str]]:
    root = Path(root)
    try:
        listed = every_campaign(root)
    except ContentError as broken:
        return {}, [str(broken)]
    if not listed:
        return {}, [f"no world in {root / 'worlds'}"]
    contents, problems = {}, _twice(listed, "act")
    for world, act in listed:
        if act in contents:
            continue
        try:
            contents[act] = load(root, world, act)
        except ContentError as broken:
            problems.append(f"{act}: {broken}")
    zones = [(content.world.get("id", ""), zone) for content in contents.values() for zone in content.zones]
    problems += _twice(sorted(set(zones)), "zone")
    return contents, problems


def _twice(pairs: list[tuple[str, str]], what: str) -> list[str]:
    """One problem for each id (act or zone) that more than one world has."""
    worlds_of: dict[str, list[str]] = {}
    for world, key in pairs:
        worlds_of.setdefault(key, [])
        if world not in worlds_of[key]:
            worlds_of[key].append(world)
    out = []
    for key, worlds in worlds_of.items():
        if len(worlds) > 1:
            named = f"{', '.join(worlds[:-1])} and {worlds[-1]}"
            reason = " (the kit index names a zone's ground by its id)" if what == "zone" else ""
            count = "two" if len(worlds) == 2 else str(len(worlds))
            article = "an" if what == "act" else "a"
            unique = f"{article} {what} id is unique over all worlds{reason}"
            out.append(f"{what} {key}: it is in {count} worlds ({named}); {unique}")
    return out


def check_all(contents: Mapping[str, Content], art_root, voices_file=None) -> list[str]:
    found = {campaign: check(content, art_root, voices_file) for campaign, content in contents.items()}
    shared = set.intersection(*(set(lines) for lines in found.values())) if len(found) > 1 else set()
    out = [f"{EVERY}: {line}" for line in _in_order(found, shared)]
    for campaign, lines in found.items():
        out += [f"{campaign}: {line}" for line in lines if line not in shared]
    return out


def _in_order(found: dict[str, list[str]], shared: set[str]) -> list[str]:
    """The shared problems in the order the first campaign found them."""
    first = next(iter(found.values()), [])
    return [line for line in dict.fromkeys(first) if line in shared]
