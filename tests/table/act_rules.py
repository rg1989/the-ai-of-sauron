"""An act made in the test (package C, the act's rules): the real Dappled Downs with some act settings changed, so
the rules of a dark act (slay, quests that finish, a refuge) are proved on real zones and people without writing an
act into content/. Nothing here changes the loaded content: each call is a new frozen Content.

    act_content(**changes) -> Content     the real content, its act with these fields replaced
    slay_content(**changes) -> Content    the same with "defeat": "slay" and house rules that say nothing of pages
    stage_of(content, rng=None, heroes=None) -> Stagehand    Roman and Nina in Well Lane (real_world.WELL_LANE)
"""

from dataclasses import replace

from game.table.stagehand import Stagehand
from tests.table.real_world import real_content, real_game

SLAY_RULES = ("Death is real in this valley. A creature at 0 HP is slain; a hero at 0 HP is down and bleeding.",)


def act_content(**changes):
    content = real_content()
    return replace(content, act=replace(content.act, **changes))


def slay_content(**changes):
    return act_content(defeat="slay", house_rules=SLAY_RULES, **changes)


def stage_of(content, rng=None, heroes=None) -> Stagehand:
    return Stagehand(real_game(heroes), content, rng)
