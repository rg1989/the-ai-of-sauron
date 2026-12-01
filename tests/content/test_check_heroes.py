"""The numbers written in content/heroes/*.json equal the book's derivation (docs/heroes.md section 1).

Hit points, AC, speed, initiative, the proficiency bonus, every check and save, and each weapon attack written in
the file (as made with what the hero holds at Begin, or drawn with both hands free).
"""

import copy
from dataclasses import replace

from game.content.check_heroes import problems
from tests.table.real_world import real_content


def with_hero(hero: str, change) -> object:
    content = real_content()
    sheet = copy.deepcopy(content.heroes[hero])
    change(sheet)
    return replace(content, heroes={**content.heroes, hero: sheet})


def test_the_ready_heroes_follow_the_book():
    assert problems(real_content()) == []


def test_a_wrong_ac_is_a_problem():
    found = problems(with_hero("nina", lambda s: s.update(ac=14)))
    assert found == ["hero nina: ac is 14 in the file, the book gives 13 (leather armor)"]


def test_a_wrong_check_is_a_problem():
    found = problems(with_hero("roman", lambda s: s["checks"].update(arcana=4)))
    assert found == ["hero roman: check arcana is 4 in the file, the book gives 5"]


def test_a_wrong_weapon_attack_is_a_problem():
    def change(sheet):
        sheet["attacks"][0]["damage"] = "1d6-1"

    found = problems(with_hero("roman", change))
    assert found == ["hero roman: attack quarterstaff damage is 1d6-1 in the file, the book gives 1d8-1"]


def test_without_the_rules_nothing_is_checked():
    assert problems(replace(real_content(), rules={})) == []
