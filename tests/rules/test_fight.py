from game.rules import fight
from tests.rules.boards import Dice, cell, content, figure, game, zone

FIELD = [".........."] * 4


def table(*extra):
    """Roman (init 1) and Nina (init 2), two kobolds Nib and Gorp (init 2), Folio the companion."""
    figures = [
        figure("roman", "A1", init=1, speed=7),
        figure("nina", "B1", init=2),
        figure("nib", "F3", side="foe", init=2),
        figure("gorp", "G3", side="foe", init=2),
        figure("folio", "A2", side="friend", follows="party", init=5, attacks=[]),  # no attacks: stays out (allies.py)
        *extra,
    ]
    return game(figures), content(zone(FIELD))


def test_initiative_is_d20_plus_init_highest_first():
    g, c = table()
    # rolled in this order: the heroes by seat, then the foes as named
    started = fight.start(g, c, ["nib", "gorp"], Dice(5, 17, 10, 2))
    assert started is g.fight
    assert g.fight.order == ["nina", "nib", "roman", "gorp"]
    assert g.fight.inits == {"roman": 6, "nina": 19, "nib": 12, "gorp": 4}
    assert g.fight.round == 1
    assert g.fight.current == "nina"


def test_ties_go_to_the_heroes():
    g, c = table()
    fight.start(g, c, ["nib", "gorp"], Dice(11, 10, 10, 1))  # roman 12, nina 12, nib 12, gorp 3
    assert g.fight.order == ["roman", "nina", "nib", "gorp"]


def test_the_opener_acts_first():
    g, c = table()
    fight.start(g, c, ["nib", "gorp"], Dice(5, 17, 10, 2), opener="roman")
    assert g.fight.order[0] == "roman"
    assert g.fight.current == "roman"
    assert sorted(g.fight.order) == ["gorp", "nib", "nina", "roman"]


def test_the_companion_and_heroes_elsewhere_stay_out():
    away = figure("dottie", "A1", zone_id="cellar")
    g, c = table(away)
    fight.start(g, c, ["nib"], Dice(5, 17, 10))
    assert "folio" not in g.fight.order
    assert "dottie" not in g.fight.order


def test_a_second_fight_does_not_start_while_one_runs():
    g, c = table()
    fight.start(g, c, ["nib"], Dice(5, 17, 10))
    assert fight.start(g, c, ["gorp"], Dice(1, 1, 1)) == "A fight is already under way."


def test_a_fight_needs_a_foe_here():
    g, c = table()
    assert fight.start(g, c, ["nobody"], Dice()) == "There is nobody here to fight."
    assert g.fight is None


def test_a_neutral_figure_attacked_becomes_a_foe():
    g, c = table(figure("maple", "H4", side="neutral"))
    fight.start(g, c, ["maple"], Dice(5, 17, 10))
    assert g.figures["maple"].side == "foe"
    assert "maple" in g.fight.order


def test_a_turn_begins_with_full_movement_and_the_action():
    g, c = table()
    fight.start(g, c, ["nib"], Dice(15, 2, 3), opener="roman")
    assert g.fight.move_left == 7
    assert g.fight.action_used is False


def test_a_talk_does_not_end_a_turn_but_end_turn_always_works():
    g, c = table()
    fight.start(g, c, ["nib"], Dice(15, 2, 3))  # roman 16, nina 4, nib 5
    assert g.fight.current == "roman"
    assert fight.spent(g) is False  # he only talked: nothing is spent, the turn stays his
    nxt = fight.end_turn(g)  # End turn before doing anything
    assert nxt.id == "nib"
    assert g.fight.current == "nib"
    assert g.fight.move_left == 6


def test_the_turn_is_spent_when_the_action_and_the_movement_are():
    g, c = table()
    fight.start(g, c, ["nib"], Dice(15, 2, 3))
    fight.use_action(g)
    assert fight.spent(g) is False
    g.fight.move_left = 0
    assert fight.spent(g) is True


def test_end_turn_wraps_into_the_next_round():
    g, c = table()
    fight.start(g, c, ["nib"], Dice(15, 2, 3))  # roman, nib, nina
    fight.end_turn(g)
    fight.end_turn(g)
    assert g.fight.current == "nina" and g.fight.round == 1
    assert fight.end_turn(g).id == "roman"
    assert g.fight.round == 2


def test_end_turn_skips_the_caught_the_gone_and_the_down():
    g, c = table()
    fight.start(g, c, ["nib", "gorp"], Dice(19, 1, 15, 10))  # roman 20, nib 17, gorp 12, nina 3
    g.figures["nib"].status = "caught"
    g.figures["gorp"].zone = "underburrow"  # fled down the well
    g.figures["nina"].down = True
    assert fight.end_turn(g).id == "roman"
    assert g.fight.round == 2


def test_end_turn_with_nobody_able_to_act():
    g, c = table()
    fight.start(g, c, ["nib"], Dice(15, 2, 3))
    for fid in ("roman", "nina"):
        g.figures[fid].down = True
    g.figures["nib"].status = "caught"
    assert fight.end_turn(g) is None


def test_foes_left_counts_the_standing_foes_here():
    g, c = table()
    fight.start(g, c, ["nib", "gorp"], Dice(5, 17, 10, 2))
    assert sorted(fight.foes_left(g)) == ["gorp", "nib"]
    g.figures["nib"].status = "caught"
    g.figures["gorp"].zone = "underburrow"
    assert fight.foes_left(g) == []


def test_finish_brings_the_down_heroes_round():
    g, c = table()
    fight.start(g, c, ["nib"], Dice(5, 17, 10))
    g.figures["nina"].hp = 0
    g.figures["nina"].down = True
    fight.finish(g)
    assert g.fight is None
    assert g.figures["nina"].hp == 1
    assert g.figures["nina"].down is False


# The owner, 2026-11-15 ("Yes, half health"): a beaten party got up at 1 HP and the thieves' next blow, right after
# the arrival below, put Nina down again (recordings/mine/final2-lost-run). A beaten party comes round at half its
# health.
def test_a_beaten_party_comes_round_at_half_its_health_rounded_up():
    g, c = table()
    fight.start(g, c, ["nib"], Dice(5, 17, 10))
    g.figures["roman"].max_hp, g.figures["nina"].max_hp = 8, 9
    for hero in ("roman", "nina"):
        g.figures[hero].hp, g.figures[hero].down = 0, True
    fight.finish(g)
    assert g.figures["roman"].hp == 4
    assert g.figures["nina"].hp == 5
    assert not g.figures["roman"].down and not g.figures["nina"].down


# Review of the half-health change: every hero got its hp in one go, so the first hero's rise cue already carried
# the second one standing, and the page stood her up by a plain sync. Each one is told the moment it comes round.
def test_finish_tells_each_one_the_moment_it_comes_round_while_the_next_is_still_down():
    g, c = table()
    fight.start(g, c, ["nib"], Dice(5, 17, 10))
    g.figures["roman"].max_hp, g.figures["nina"].max_hp = 8, 9
    for hero in ("roman", "nina"):
        g.figures[hero].hp, g.figures[hero].down = 0, True
    told = []
    fight.finish(g, lambda fig, gained: told.append((fig.id, gained, g.figures["roman"].hp, g.figures["nina"].hp)))
    assert {(who, gained) for who, gained, _, _ in told} == {("roman", 4), ("nina", 5)}
    first, second = told
    assert first[2:] in ((4, 0), (0, 5))  # only the first one has come round
    assert second[2:] == (4, 5)


def test_a_joiner_slots_in_by_initiative_and_the_current_figure_keeps_its_turn():
    g, c = table()
    fight.start(g, c, ["nib"], Dice(17, 4, 10))  # roman 18, nib 12, nina 6
    fight.end_turn(g)
    assert g.fight.current == "nib"
    g.fight.move_left = 3
    g.fight.action_used = True
    assert fight.join(g, "gorp", Dice(13)) is True  # gorp 15: before nib
    assert g.fight.order == ["roman", "gorp", "nib", "nina"]
    assert g.fight.current == "nib"
    assert (g.fight.move_left, g.fight.action_used) == (3, True)
    assert fight.end_turn(g).id == "nina"
    assert fight.end_turn(g).id == "roman"
    assert fight.end_turn(g).id == "gorp"  # the joiner acts from the next round on


def test_a_joiner_after_the_current_figure_acts_this_round():
    g, c = table()
    fight.start(g, c, ["nib"], Dice(17, 4, 10))  # roman 18, nib 12, nina 6
    fight.join(g, "gorp", Dice(1))  # gorp 3: last
    assert g.fight.order == ["roman", "nib", "nina", "gorp"]
    assert g.fight.current == "roman"


def test_a_joiner_in_a_later_round_keeps_everyone_turn():
    g, c = table()
    fight.start(g, c, ["nib"], Dice(17, 4, 10))
    for _ in range(4):
        fight.end_turn(g)
    assert (g.fight.round, g.fight.current) == (2, "nib")
    fight.join(g, "gorp", Dice(20))  # gorp 22: first
    assert (g.fight.round, g.fight.current) == (2, "nib")
    seen = [fight.end_turn(g).id for _ in range(4)]
    assert seen == ["nina", "gorp", "roman", "nib"]


def test_join_refuses_the_ones_already_in_or_elsewhere():
    g, c = table(figure("dottie", "A1", zone_id="cellar"))
    fight.start(g, c, ["nib"], Dice(17, 4, 10))
    assert fight.join(g, "nib", Dice(5)) is False
    assert fight.join(g, "dottie", Dice(5)) is False
    assert fight.join(g, "nobody", Dice(5)) is False


def test_a_step_in_a_fight_spends_movement():
    g, c = table()
    fight.start(g, c, ["nib"], Dice(17, 4, 10), opener="roman")
    steps, cost = fight.step(g, c, "roman", cell("D1"))
    assert cost == 3
    assert g.fight.move_left == 4
    assert fight.step(g, c, "roman", cell("J1")) == "J1 is out of reach."
    assert fight.step(g, c, "nina", cell("B2")) == "It is not your turn."


def test_a_step_to_a_figure_beyond_the_movement_left_is_refused_and_spends_nothing():
    g = game([figure("roman", "A1", speed=6), figure("nib", "J4", side="foe")])
    c = content(zone(["............"] * 5))
    fight.start(g, c, ["nib"], Dice(10, 10), opener="roman")
    assert fight.step(g, c, "roman", "nib") == "Nib is out of reach."
    assert g.figures["roman"].cell == cell("A1") and g.fight.move_left == 6
    assert fight.step(g, c, "roman", cell("J1")) == "J1 is out of reach."


def test_outside_a_fight_a_step_is_a_free_walk():
    g, c = table()
    g.noticed += ["nib", "gorp"]  # they saw the party already: nothing stops the walk (tests/rules/test_watch.py)
    steps, cost = fight.step(g, c, "roman", cell("H1"))
    assert cost == 7
    assert g.fight is None


def test_heroes_left_counts_the_standing_heroes_of_the_fight():
    g, c = table()
    fight.start(g, c, ["nib"], Dice(5, 17, 10))
    assert fight.heroes_left(g) == ["nina", "roman"]  # in initiative order
    g.figures["roman"].down = True
    g.figures["nina"].down = True
    assert fight.heroes_left(g) == []
