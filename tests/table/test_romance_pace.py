"""Romance that keeps its own rules, in code (final play of The Invitation: Ilona, who warms slowly, went from warm
to lover in two replies). game/table/romance_pace.py:

- pace: a bond with a person moves up at most once in N of the DM's replies in which that hero spoke with that person
  (the reply answers the hero's player, and the person has a line in it): quick 1, steady 2, slow 4. The game
  counts events, never time. Until then the bond act is refused with the reason; moving down is always allowed.
- limit: a romance's `"limit": "warm" | "close"` is as far as the bond ever goes.
- an interlude needs the bond lover with every person named (no longer close).
"""

from dataclasses import replace

import pytest

from game.dm import acts
from game.dm.acts.base import Ctx
from game.state import romance
from game.table import romance_pace
from game.table.refusal import Refused
from game.table.stagehand import Stagehand
from tests.table.mature_act import MAPLE, MARKET, MAYOR, mature_content, mature_stage
from tests.table.real_world import real_game


def stage_with(**romances) -> Stagehand:
    content = mature_content()
    people = dict(content.act.people)
    for pid, own in romances.items():
        people[pid] = replace(people[pid], romance=own)
    return Stagehand(real_game(MARKET), replace(content, act=replace(content.act, people=people)))


def bond(stage, to, person="mayor", hero="roman", said="I tell him a good speech."):
    acts.apply(stage, "bond", {"hero": hero, "person": person, "to": to}, Ctx(hero=hero, said=said))


def refused(stage, to, person="mayor", **more) -> str:
    with pytest.raises(Refused) as why:
        bond(stage, to, person, **more)
    return why.value.reason


def talk(stage, person="mayor", hero="roman"):
    """One DM reply to the hero's words in which the person spoke."""
    romance_pace.count_talks(stage.game, stage.content, hero, [{"kind": "line", "by": person, "text": "Hm."}])


def test_the_paces_are_counted_in_talks():
    assert romance_pace.PACES == {"quick": 1, "steady": 2, "slow": 4}


def test_the_first_move_up_is_free_then_a_slow_person_waits_four_talks():
    stage = mature_stage()  # the mayor's pace is slow
    bond(stage, "warm")  # this reply is the first talk
    talk(stage)
    why = refused(stage, "close")
    assert why == (
        "Mayor Hollyhock Butterbun warms slowly: the bond with Roman moves up again only after 3 more talks "
        "between them. Keep it warm and let it show in words."
    )
    for _ in range(2):
        talk(stage)
    assert "after 1 more talk " in refused(stage, "close")
    talk(stage)
    bond(stage, "close")
    assert romance.bond_of(stage.game, "roman", "mayor") == "close"


def test_a_steady_person_moves_up_every_second_talk_and_a_quick_one_every_talk():
    stage = mature_stage()  # Maple is steady
    bond(stage, "warm", "maple")
    talk(stage, "maple")
    assert "after 1 more talk " in refused(stage, "close", "maple")
    talk(stage, "maple")
    bond(stage, "close", "maple")
    quick = stage_with(maple={**MAPLE, "pace": "quick"})
    bond(quick, "warm", "maple")
    talk(quick, "maple")
    bond(quick, "close", "maple")
    assert romance.bond_of(quick.game, "roman", "maple") == "close"


def test_talks_are_counted_only_with_the_person_who_spoke_and_the_hero_whose_player_spoke():
    stage = mature_stage()
    romance_pace.count_talks(stage.game, stage.content, "roman", [{"kind": "line", "by": "narrator", "text": "Hm."}])
    romance_pace.count_talks(stage.game, stage.content, "roman", [{"kind": "line", "by": "maple", "text": "Hi."}])
    romance_pace.count_talks(
        stage.game,
        stage.content,
        "roman",
        [{"kind": "line", "by": "maple", "text": "Hi."}, {"kind": "line", "by": "maple", "text": "Again."}],
    )
    assert stage.game.talks == {"maple:roman": 2}  # one reply is one talk however many lines


def test_moving_down_is_always_allowed():
    stage = mature_stage()
    bond(stage, "warm")
    bond(stage, "stranger")
    assert romance.bond_of(stage.game, "roman", "mayor") == "stranger"


def test_a_limit_is_as_far_as_the_bond_goes():
    stage = stage_with(maple={**MAPLE, "pace": "quick", "limit": "close"})
    romance.set_bond(stage.game, "roman", "maple", "close")
    why = refused(stage, "lover", "maple")
    assert why == (
        "Maple Crumbsworth goes no further than close in this story: leave bond out, and let the answer show "
        "in words."
    )
    bond(stage, "warm", "maple")  # down is allowed


def test_an_interlude_needs_lover_not_close():
    stage = mature_stage()
    romance.set_bond(stage.game, "roman", "maple", "close")
    with pytest.raises(Refused) as why:
        acts.apply(stage, "interlude", {"hero": "roman", "with": ["maple"]}, Ctx(hero="roman", said="Stay."))
    assert why.value.reason == ("Maple Crumbsworth is only close with Roman: an interlude needs lover (bond first).")
    romance.set_bond(stage.game, "roman", "maple", "lover")
    acts.apply(stage, "interlude", {"hero": "roman", "with": ["maple"]}, Ctx(hero="roman", said="Stay."))
    assert stage.game.interlude["with"] == ["maple"]


def test_the_counts_are_saved():
    from dataclasses import asdict

    from game.state.store import game_from

    stage = mature_stage()
    bond(stage, "warm")
    talk(stage)
    again = game_from(asdict(stage.game))
    assert again.talks == {"mayor:roman": 1} and again.bond_up == {"mayor:roman": 1}


def test_the_mayor_is_slow():
    assert MAYOR["pace"] == "slow" and mature_content().act.people["mayor"].romance["pace"] == "slow"


def test_a_reply_to_the_hero_s_words_in_which_the_person_speaks_is_a_talk(tmp_path):
    from game.table.identity import Player
    from tests.table.tables import HOST, Echo, close, make_table, reply, say

    table = make_table(tmp_path, brain=Echo(reply(say("maple", "Flattery, sir? Have a bun."))))
    try:
        table.content = mature_content()
        table.game = real_game(MARKET)
        table.subscribe(HOST)
        table.subscribe(Player("p2", ""))
        table.command(HOST, "say", {"seat": 1, "text": "Your buns are the best in the Downs, Maple."})
        assert table.idle(10)
        assert table.game.talks == {"maple:roman": 1}
    finally:
        close(table)


def test_bond_up_without_npc_say_line_does_not_end_up_one_ahead():
    # Maple has pace=steady (2). Move up on a narrator-only turn (no line by maple),
    # then count_talks for that turn (maple did not speak). Two talks later, close must succeed.
    stage = mature_stage()  # Maple is steady (2)
    bond(stage, "warm", "maple")
    romance_pace.count_talks(
        stage.game,
        stage.content,
        "roman",
        [{"kind": "line", "by": "narrator", "text": "Maple smiles warmly across the counter."}],
    )
    assert stage.game.talks.get("maple:roman", 0) == 0
    assert stage.game.bond_up["maple:roman"] == 0
    # Turn 2 (1 talk): still needs 1 more talk
    assert "after 1 more talk " in refused(stage, "close", "maple")
    talk(stage, "maple")
    # Turn 3 (2nd talk): must now succeed (not off-by-one!)
    bond(stage, "close", "maple")
    assert romance.bond_of(stage.game, "roman", "maple") == "close"
