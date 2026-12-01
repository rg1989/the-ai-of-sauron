"""The odds of the first fight (tools/odds.py): two heroes against the pie thieves Nib and Gorp in Well Lane,
played many times with the real rules and seeded dice, no DM, no network, no screen. The guard (90 in 100) is
counted at "story", the level a new game starts at, and holds the same numbers as before the difficulty existed.
"""

import random

from game.rules.difficulty import LEVELS
from tools.odds import main
from tools.odds_fight import count
from tools.odds_policy import best, plain
from tools.odds_setup import OPENINGS, begin, content_of, prepare

PAIR = ("roman", "nina")
WIZARDS = ("ozzie-puddlegum", "pyrrick-kettlescale")  # quarterstaff +1, 8 HP, AC 11: the weakest pair
LEVEL_IDS = [level.id for level in LEVELS]


def started(opening: str, seed: int = 1):
    content = content_of()
    return begin(content, prepare(content, PAIR, opening), random.Random(seed)), content


def test_the_same_seed_gives_the_same_count():
    content = content_of()
    first = count(content, PAIR, "saw", "plain", fights=60, seed=5)
    again = count(content, PAIR, "saw", "plain", fights=60, seed=5)
    assert first == again
    assert first.fights == 60


def test_a_fight_always_ends_with_the_heroes_standing_or_all_down():
    content = content_of()
    for opening in OPENINGS:
        for policy in ("plain", "best"):
            tally = count(content, PAIR, opening, policy, fights=40, seed=9)
            assert tally.stalled == 0, (opening, policy)
            assert tally.wins + tally.losses == 40


def test_in_the_saw_opening_the_thief_that_saw_a_hero_acts_first():
    game, _ = started("saw")
    assert game.fight.current == "nib"
    assert sorted(game.fight.order) == ["gorp", "nib", "nina", "roman"]


def test_in_the_blow_opening_the_hero_nearest_a_thief_strikes_first():
    game, _ = started("blow")
    assert game.figures[game.fight.current].side == "hero"
    assert game.fight.current == "roman"


def test_the_rematch_puts_both_heroes_first_at_half_health_below_the_well():
    game, _ = started("rematch")
    assert game.zone == "underburrow"
    assert sorted(game.fight.order[:2]) == ["nina", "roman"]
    for hero in PAIR:
        fig = game.figures[hero]
        assert fig.hp == (fig.max_hp + 1) // 2
    assert {game.figures[t].hp for t in ("nib", "gorp")} == {game.figures["nib"].max_hp}


def test_a_plain_hero_goes_for_the_nearest_thief_with_its_first_attack_that_reaches():
    game, content = started("blow")
    result = plain(game, content, "roman", random.Random(3))
    assert result["by"] == "roman"
    assert result["target"] == "nib"
    assert result["attack"] == "quarterstaff"


def test_a_best_hero_casts_its_spell_attack():
    game, content = started("blow")
    result = best(game, content, "roman", random.Random(3))
    assert result["attack"] == "fire-bolt"


def test_a_best_hero_finishes_a_hurt_thief_with_the_spell_that_always_hits():
    game, content = started("blow")
    game.figures["nib"].hp = 2
    result = best(game, content, "roman", random.Random(3))
    assert result["attack"] == "magic-missile"
    assert result["target"] == "nib"
    assert game.figures["nib"].status == "caught"


def test_the_table_names_the_pair_the_opening_and_the_win_rate(capsys):
    assert main(["--fights", "10", "--opening", "saw", "--seed", "4"]) == 0
    out = capsys.readouterr().out
    assert "roman+nina" in out
    assert "saw" in out
    assert "%" in out


def test_roman_and_nina_who_simply_attack_win_at_least_90_in_100_in_every_opening_the_rematch_too():
    content = content_of()
    for opening in OPENINGS:
        tally = count(content, PAIR, opening, "plain", fights=100, seed=2026)
        assert tally.wins >= 90, (opening, tally)


def test_two_wizards_the_weakest_pair_who_simply_attack_win_at_least_90_in_100():
    """The rematch at 85: since a hit may deal 0 by the book (SRD 5.2.1 Damage Rolls; their quarterstaff is 1d8-1),
    the weakest pair swinging staves wins it about 89 in 100 (1000 fights), down from about 90.5 with the old floor
    of 1 (docs/notes/heroes.md, Changed during the fix round). Any spell, or any other pair, keeps it over 9 in 10."""
    content = content_of()
    for opening in OPENINGS:
        tally = count(content, WIZARDS, opening, "plain", fights=100, seed=2026)
        assert tally.wins >= (85 if opening == "rematch" else 90), (opening, tally)


# The difficulty (docs/SPEC.md section 5a): the content holds the book's numbers (Nib and Gorp AC 12, claws +2) and
# the level moves a foe's AC and to-hit at each roll. The tool counts at the new-game level ("story") unless told.


def test_the_count_is_made_at_the_level_a_new_game_starts_at():
    content = content_of()
    assert prepare(content, PAIR, "saw").game.difficulty == "story"
    assert prepare(content, PAIR, "saw", "hard").game.difficulty == "hard"
    plain_count = count(content, PAIR, "saw", "plain", fights=40, seed=5)
    assert plain_count == count(content, PAIR, "saw", "plain", fights=40, seed=5, level="story")


def test_the_header_names_the_level_and_the_thieves_numbers_after_it(capsys):
    assert main(["--fights", "5", "--opening", "saw", "--policy", "plain", "--difficulty", "easy"]) == 0
    out = capsys.readouterr().out
    assert "thieves as written: nib hp 5 ac 12 claws +2 1d3" in out
    assert "difficulty easy (foes -2): nib ac 10 claws +0" in out
    lines = [ln for ln in out.splitlines() if ln.startswith("easy ")]
    assert len(lines) == 1 and "roman+nina" in lines[0]
    assert out.splitlines()[3].split()[0] == "level"


def test_all_levels_counts_every_level_and_every_opening_with_plain_play(capsys):
    assert main(["--fights", "3", "--all-levels"]) == 0
    out = capsys.readouterr().out
    rows = [
        ln.split() for ln in out.splitlines() if ln.split() and ln.split()[0] in ("story", "easy", "standard", "hard")
    ]
    assert [(r[0], r[2], r[3]) for r in rows] == [
        (level, opening, "plain") for level in ("story", "easy", "standard", "hard") for opening in OPENINGS
    ]


def test_no_level_is_easier_than_the_level_before_it_in_the_rematch():
    content = content_of()
    wins = [count(content, PAIR, "rematch", "plain", fights=300, seed=2026, level=lv).wins for lv in LEVEL_IDS]
    assert wins == sorted(wins, reverse=True), dict(zip(LEVEL_IDS, wins, strict=True))
    assert wins[0] > wins[-1]
