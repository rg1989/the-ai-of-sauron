"""The board and the DM's words for a beaten creature, in both defeat modes (game/rules/defeat.py): a caught one
bursts (today), a slain one plays `slain` (it falls, lies, fades), a rested one plays `rest`. Real content: Roman and
Nina beside Nib and Gorp in Well Lane; the slay act is the same act with "defeat": "slay"."""

from game.state.model import Fight
from game.table import creatures, telling
from game.table.stagehand import Stagehand
from tests.rules.boards import Dice
from tests.table.act_rules import slay_content, stage_of
from tests.table.real_world import ids_in, kinds_of, real_content, real_game, real_stage

ROMAN_FIRST = (10, 5, 5, 5)  # initiative: Roman 11, Nina 7, Nib 7, Gorp 7
KILLING_BLOW = (*ROMAN_FIRST, 20, 8, 8)  # a critical hit that takes Nib to 0


def test_a_catch_act_still_bursts_its_beaten_creature():
    stage = real_stage(Dice(*KILLING_BLOW))
    result = stage.attack("roman", "nib", "quarterstaff")
    assert kinds_of(stage.take())[-1] == "burst"
    fact, plain = telling.blow(stage.game, result)
    assert "burst into paper pages that flew home to Folio: caught." in fact and "bursts into pages" in plain


def test_a_slay_act_plays_slain_and_the_creature_leaves_the_snapshot_with_it():
    stage = stage_of(slay_content(), Dice(*KILLING_BLOW))
    result = stage.attack("roman", "nib", "quarterstaff")
    events = stage.take()
    assert kinds_of(events) == ["turn", "roll", "attack", "hit", "drop", "drop", "slain"]
    assert "nib" in ids_in(events[5]) and "nib" not in ids_in(events[6])
    assert stage.game.figures["nib"].status == "slain" and stage.game.pages == []
    fact, plain = telling.blow(stage.game, result, mode="slay")
    assert "Nib is dead." in fact and "page" not in fact.lower() and plain.endswith("Nib falls dead.")


def test_a_slay_act_rests_a_creature_laid_to_rest_with_the_rested_cue():
    stage = stage_of(slay_content())
    stage.catch("gorp", "befriend")
    events = stage.take()
    assert kinds_of(events) == ["drop", "rested"]
    assert events[-1]["who"] == "gorp" and "gorp" not in ids_in(events[-1])
    assert stage.game.figures["gorp"].status == "rested"


def test_a_catch_act_bursts_a_befriended_creature_as_today():
    stage = real_stage()
    stage.catch("gorp", "befriend")
    assert kinds_of(stage.take()) == ["drop", "burst"]


class Work:
    def __init__(self, game, content):
        self.content = content
        self.stage = Stagehand(game, content, Dice(10))

    @property
    def game(self):
        return self.stage.game

    def publish(self):
        pass

    def clear_end_pending(self):
        pass


def won(status_nib: str, status_gorp: str):
    game = real_game()
    game.fight = Fight(order=["roman", "nib", "nina", "gorp"], move_left=6)
    game.figures["nib"].status, game.figures["gorp"].status = status_nib, status_gorp
    return game


def test_the_aftermath_of_a_slay_act_says_who_is_dead_and_who_is_at_rest():
    ask, _ = creatures.close_fight(Work(won("slain", "rested"), slay_content()))
    assert "Nib is dead." in ask and "Gorp is at rest." in ask and "page" not in ask.lower()


def test_the_aftermath_of_a_catch_act_is_as_today():
    ask, _ = creatures.close_fight(Work(won("caught", "caught"), real_content()))
    assert "Nib was caught: its page is home." in ask and "Gorp was caught: its page is home." in ask


def test_a_beaten_party_of_a_slay_act_is_down_and_bleeding_not_knocked_silly():
    game = real_game()
    game.fight = Fight(order=["roman", "nib", "nina", "gorp"], move_left=6)
    for hero in ("roman", "nina"):
        game.figures[hero].hp, game.figures[hero].down = 0, True
    ask, _ = creatures.close_fight(Work(game, slay_content()))
    assert "down and bleeding" in ask and "knocked silly" not in ask
