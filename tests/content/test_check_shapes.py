"""A cone or a cube in the spell catalogue (game/content/check_spells.py, docs/heroes.md section 8): a shape is a
cone or a cube of a whole number of squares, starts at the caster, is aimed at a foe and is saved against; a push
is a whole number of squares, of a shape spell."""

import copy
from dataclasses import replace

from game.content.check_spells import problems
from tests.table.real_world import real_content


def with_spell(sid: str, **changes) -> object:
    content = real_content()
    rules = copy.deepcopy(content.rules)
    rules["spells"]["spells"][sid].update(changes)
    return replace(content, rules=rules)


def test_the_catalogue_accepts_burning_hands_and_thunderwave():
    spells = real_content().rules["spells"]["spells"]
    assert spells["burning-hands"]["shape"] == {"kind": "cone", "size": 3}
    assert spells["thunderwave"]["shape"] == {"kind": "cube", "size": 3} and spells["thunderwave"]["push"] == 2
    assert problems(real_content()) == []


def test_a_bad_shape_is_refused():
    found = problems(with_spell("burning-hands", shape={"kind": "sphere", "size": 3}))
    assert found == ["spell burning-hands: a shape is a cone or a cube of 1 square or more"]
    found = problems(with_spell("thunderwave", shape={"kind": "cube", "size": 0}))
    assert found == ["spell thunderwave: a shape is a cone or a cube of 1 square or more"]
    found = problems(with_spell("burning-hands", range=3, aim="friend", roll="attack"))
    assert found == [
        "spell burning-hands: a shape starts at the caster (range self)",
        "spell burning-hands: a shape is aimed at a foe",
        "spell burning-hands: a shape is a saving throw spell",
    ]


def test_a_push_is_a_whole_number_of_squares_of_a_shape_spell():
    assert problems(with_spell("thunderwave", push="far")) == [
        "spell thunderwave: a push is a whole number of squares, of a shape spell"
    ]
    assert problems(with_spell("shatter", push=2)) == [
        "spell shatter: a push is a whole number of squares, of a shape spell"
    ]
