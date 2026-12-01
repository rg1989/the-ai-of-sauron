"""One long rest a day (SRD 5.2.1: 16 hours must pass before the next). The game has no clock: after a long rest
another is refused until the party has fought or travelled to another zone. A spell of a minute or ten cast
outside a fight ends when the party travels on (round 2 audit, finding 3). Real content: Thimblewick allows one."""

from game.rules import fight, rest
from tests.rules.boards import Dice
from tests.table.real_world import real_content, real_stage

PARTY = {"dottie-ironmuffin": "J24", "nina": "J23"}
WELL = (9, 25)  # Thimblewick's way down to the Underburrow


def _rested(stage):
    rest.begin(stage.game, stage.content, "long")
    rest.end(stage.game)


def test_a_second_long_rest_is_refused_until_something_happens():
    stage = real_stage(Dice(), PARTY)
    _rested(stage)
    assert rest.refusal(stage.game, stage.content, "long") == "The party has only just rested."
    assert rest.refusal(stage.game, stage.content, "short") is None


def test_a_fight_since_the_last_long_rest_allows_another():
    stage = real_stage(Dice(10, 10, 10, 10), PARTY)
    _rested(stage)
    fight.start(stage.game, stage.content, ["nib"], stage.rng)
    stage.game.fight = None
    assert rest.refusal(stage.game, real_content(), "long") is None


def test_travel_since_the_last_long_rest_allows_another_and_ends_a_minute_spell():
    stage = real_stage(Dice(), PARTY)
    _rested(stage)
    nina = stage.game.figures["nina"]
    nina.effects = [{"spell": "bless", "name": "Bless", "by": "nina", "kind": "bless", "lasts": "fight"}]
    stage.travel(WELL)
    assert stage.game.zone == "underburrow" and nina.effects == []
    stage.game.zone = "thimblewick"
    assert rest.refusal(stage.game, stage.content, "long") is None
