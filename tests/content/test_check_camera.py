"""The check of a zone's `diorama.camera` (game/content/check_camera.py): the opening view's yaw in degrees."""

from dataclasses import replace

from game.content import check_camera
from game.content.load import load
from tests.table.real_world import ROOT, real_content


def test_the_real_zones_pass_and_karnholt_opens_turned():
    """Owner, 2026-11-22: Karnholt opens turned 45 degrees (he tried north up and asked for the diagonal back)."""
    assert check_camera.problems(real_content()) == []
    karnholt = load(ROOT, act="the-invitation")
    assert check_camera.problems(karnholt) == []
    assert karnholt.zones["karnholt"].diorama["camera"] == {"yaw": 45}


def test_a_yaw_that_is_not_a_number_is_named():
    content = real_content()
    zone = content.zones["thimblewick"]
    for yaw in ("north", 400, True):
        bad = replace(
            content,
            zones={**content.zones, "thimblewick": replace(zone, diorama={**zone.diorama, "camera": {"yaw": yaw}})},
        )
        assert check_camera.problems(bad) == [
            f"zone thimblewick: diorama camera is {{\"yaw\": <degrees, -180 to 180>}}, not {{'yaw': {yaw!r}}}"
        ]
