"""The ground past a zone's edge (web/js/board/ground-beyond.js): a zone's `diorama` may say `"beyond": "plain"`
(plain ground in the painting's border colour, darkened); without it the painting runs on mirrored, as before.

    problems(content) -> list[str]
"""

from game.content.model import Content

KINDS = ("plain",)


def problems(content: Content) -> list[str]:
    out = []
    for zone in content.zones.values():
        beyond = zone.diorama.get("beyond") if isinstance(zone.diorama, dict) else None
        if beyond is not None and beyond not in KINDS:
            out.append(f'zone {zone.id}: diorama beyond is "plain" or left out (mirrored), not {beyond!r}')
    return out
