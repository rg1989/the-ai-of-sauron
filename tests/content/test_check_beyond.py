"""The check of a zone's `diorama.beyond` (game/content/check_beyond.py): "plain" or left out."""

from dataclasses import replace

from game.content import check_beyond
from game.content.load import load
from tests.table.real_world import ROOT, real_content


def test_the_real_zones_pass_and_the_churchyard_asks_for_plain_ground():
    assert check_beyond.problems(real_content()) == []
    karnholt = load(ROOT, act="the-invitation")
    assert check_beyond.problems(karnholt) == []
    assert karnholt.zones["churchyard"].diorama["beyond"] == "plain"
    assert "beyond" not in real_content().zones["thimblewick"].diorama


def test_another_word_is_named():
    content = real_content()
    zone = content.zones["thimblewick"]
    bad = replace(
        content, zones={**content.zones, "thimblewick": replace(zone, diorama={**zone.diorama, "beyond": "sea"})}
    )
    assert check_beyond.problems(bad) == [
        "zone thimblewick: diorama beyond is \"plain\" or left out (mirrored), not 'sea'"
    ]
