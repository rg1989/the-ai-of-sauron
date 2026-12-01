"""The odds of a fight of any campaign (tools/odds.py --campaign <act> --foes <id,...>): the act's placed foes against
pairs of its ready heroes, with the real rules, the same seeded dice and the same table as the pie fight. Without
--campaign the tool counts the pie fight as before (tests/tools/test_odds.py holds its numbers)."""

import pytest

from game.rules.grid import distance
from tools.odds import main
from tools.odds_campaign import campaign_of, count_campaign, prepare_campaign

ACT = "the-invitation"
PAIR = ("roman", "nina")


def test_in_the_blow_opening_the_heroes_stand_behind_the_foe_and_the_first_strikes():
    content = campaign_of(None, ACT)
    ready = prepare_campaign(content, PAIR, ("henrik",), "blow")
    henrik = ready.game.figures["henrik"]
    assert henrik.cell == (46, 18) and henrik.facing == 90  # at the lych-gate, facing it (east)
    assert ready.game.figures["roman"].cell == (45, 18)  # right behind him
    assert distance(ready.game.figures["nina"].cell, henrik.cell) == 1
    assert ready.opener == "roman" and ready.first == []


def test_in_the_saw_opening_the_heroes_stand_two_squares_off_and_the_foe_acts_first():
    content = campaign_of(None, ACT)
    ready = prepare_campaign(content, PAIR, ("henrik",), "saw")
    henrik = ready.game.figures["henrik"].cell
    assert ready.game.figures["roman"].cell == (44, 18)
    assert distance(ready.game.figures["nina"].cell, henrik) == 2
    assert ready.opener is None and ready.first == ["henrik"]


def test_the_game_is_the_campaigns_own():
    content = campaign_of(None, ACT)
    game = prepare_campaign(content, PAIR, ("henrik",), "blow", "hard").game
    assert (game.world, game.act, game.zone, game.difficulty) == ("karnholt-vale", ACT, "karnholt", "hard")


def test_the_same_seed_gives_the_same_count_and_a_fight_always_ends():
    content = campaign_of(None, ACT)
    first = count_campaign(content, PAIR, ("henrik",), "saw", "plain", fights=40, seed=5)
    assert first == count_campaign(content, PAIR, ("henrik",), "saw", "plain", fights=40, seed=5)
    assert first.stalled == 0 and first.wins + first.losses == 40


def test_a_foe_the_act_does_not_place_or_a_friend_is_refused():
    content = campaign_of(None, ACT)
    with pytest.raises(SystemExit, match="nobody"):
        prepare_campaign(content, PAIR, ("dragon",), "blow")
    with pytest.raises(SystemExit, match="side"):
        prepare_campaign(content, PAIR, ("lord",), "blow")


def test_the_table_names_the_foes_as_written_and_at_the_level(capsys):
    argv = ["--campaign", ACT, "--foes", "henrik", "--heroes", "roman,nina", "--fights", "5", "--difficulty", "easy"]
    assert main([*argv, "--opening", "blow", "--policy", "plain"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0] == "foes as written: henrik hp 15 ac 8 slam +3 1d8+1"
    assert out[1] == "difficulty easy (foes -2): henrik ac 6 slam +1"
    assert out[2] == "5 fights a line, seed 1"
    assert out[3].split()[0] == "level"
    assert out[4].split()[:4] == ["easy", "roman+nina", "blow", "plain"]


def test_a_campaign_counts_every_pair_both_openings_and_both_policies_by_default(capsys):
    assert main(["--campaign", ACT, "--foes", "henrik", "--fights", "2"]) == 0
    out = capsys.readouterr().out.splitlines()
    rows = [line.split() for line in out if line.startswith("story ") and "worst line" not in line]
    assert len(rows) == 21 * 2 * 2  # seven ready heroes: 21 pairs
    summaries = [line for line in out if line.startswith("story blow plain: worst line:")]
    assert len(summaries) == 1 and "median line" in summaries[0]


def test_all_levels_summarises_each_level_opening_and_policy(capsys):
    argv = ["--campaign", ACT, "--foes", "henrik", "--heroes", "roman,nina", "--fights", "2", "--all-levels"]
    assert main(argv) == 0
    out = capsys.readouterr().out.splitlines()
    rows = [line.split() for line in out if line.split() and line.split()[0] in ("story", "easy", "standard", "hard")]
    assert {(r[0], r[2], r[3]) for r in rows} == {
        (level, opening, policy)
        for level in ("story", "easy", "standard", "hard")
        for opening in ("blow", "saw")
        for policy in ("plain", "best")
    }
