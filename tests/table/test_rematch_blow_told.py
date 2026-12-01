"""A rematch opened by a hero's blow: the DM is told the heroes are ready for the thieves this time, as when the
thieves notice the party (docs/SPEC.md section 8, "Enemies see you"). Foes that beat the party in a zone cannot
notice it again there (`game.noticed` is cleared only on travel), so a blow is the likeliest way a rematch starts.
"""

from game.table import jobs
from tests.table.test_rematch_table import Work, lost_on_well_lane

# Roman's fire bolt misses (a natural 1 always misses): no damage die is rolled.
MISS = 1


def blow_below_the_well(work: Work) -> dict:
    work.stage.travel("J26")
    work.stage.take()
    work.asked.clear()
    work.stage.rng.rolls.append(MISS)
    return work.stage.attack("roman", "nib", "fire-bolt")


def test_a_hero_who_opens_the_rematch_with_a_blow_tells_the_dm_the_heroes_are_ready():
    work = lost_on_well_lane()
    result = blow_below_the_well(work)
    jobs.after_attack(work, "roman", result)
    [ask] = work.asked
    assert "ready for them this time" in ask
    assert "missed" in ask


def test_a_blow_that_opens_a_first_fight_says_nothing_of_being_ready():
    work = lost_on_well_lane()
    work.game.bested_by = []
    result = blow_below_the_well(work)
    jobs.after_attack(work, "roman", result)
    [ask] = work.asked
    assert "ready" not in ask
