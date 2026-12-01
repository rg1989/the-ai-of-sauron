"""The opening view of a zone (web/js/board/camera.js openYaw): a zone's `diorama` may say `"camera": {"yaw": 45}`,
degrees the view is turned from north up (90 puts north on the right). Left out, north is up, as before.

    problems(content) -> list[str]
"""

from game.content.model import Content


def problems(content: Content) -> list[str]:
    out = []
    for zone in content.zones.values():
        camera = zone.diorama.get("camera") if isinstance(zone.diorama, dict) else None
        if camera is not None and not _sound(camera):
            out.append(f'zone {zone.id}: diorama camera is {{"yaw": <degrees, -180 to 180>}}, not {camera!r}')
    return out


def _sound(camera) -> bool:
    if not isinstance(camera, dict) or set(camera) != {"yaw"}:
        return False
    yaw = camera["yaw"]
    return isinstance(yaw, int | float) and not isinstance(yaw, bool) and -180 <= yaw <= 180
