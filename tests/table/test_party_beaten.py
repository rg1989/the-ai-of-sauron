"""When every hero is down the thieves get away (play-1 break_it: both heroes went down four times; each time the
fight ended with the kobolds still beside them and the next blow started the same fight again, told with the same
lines). They run off with their pies along their flee route, the heroes come round at half their
health (the owner, 2026-11-15: at 1 HP the thieves' next blow put them down again)."""

from game.state.model import Fight
from game.table import creatures
from game.table.stagehand import Stagehand
from tests.rules.boards import Dice
from tests.table.real_world import real_content, real_game


class Work:
    def __init__(self, game):
        self.content = real_content()
        self.stage = Stagehand(game, self.content, Dice(10))

    @property
    def game(self):
        return self.stage.game

    def publish(self):
        pass

    def clear_end_pending(self):
        pass


def beaten():
    game = real_game()
    game.fight = Fight(order=["roman", "nib", "nina", "gorp"], move_left=6)
    for hero in ("roman", "nina"):
        game.figures[hero].hp, game.figures[hero].down = 0, True
    return game


def test_the_thieves_run_off_with_their_pies_when_every_hero_is_down():
    work = Work(beaten())
    ask, plain = creatures.close_fight(work)
    for kobold in ("nib", "gorp"):
        assert work.game.figures[kobold].zone == "underburrow"
    assert "ran off" in ask and "Nib" in ask and "Gorp" in ask
    assert [work.game.figures[h].hp for h in ("roman", "nina")] == [4, 5]  # half of 8 and of 9, rounded up
    assert "half their health" in ask and "1 hit point" not in ask
    cues = [e for e in work.stage.take() if e["kind"] == "cue"]
    assert [e["cue"] for e in cues].count("flee") == 2
    assert {e["who"]: e["amount"] for e in cues if e["cue"] == "rise"} == {"roman": 4, "nina": 5}


def test_a_won_fight_sends_nobody_running():
    game = beaten()
    game.figures["roman"].hp, game.figures["roman"].down = 5, False
    game.figures["nib"].status = "caught"
    game.figures["gorp"].status = "caught"
    work = Work(game)
    creatures.close_fight(work)
    assert [e.get("cue") for e in work.stage.take() if e["kind"] == "cue"] == ["rise"]  # Nina comes round


# Review of the half-health change: both rise cues carried the same state (both heroes up), so a screen stood the
# second hero up by the plain sync after the first one's cue. A rise cue's state has only that one newly up.
def test_each_hero_rises_in_its_own_cue_and_is_still_down_in_the_cue_before():
    work = Work(beaten())
    creatures.close_fight(work)
    rises = [e for e in work.stage.take() if e.get("cue") == "rise"]
    first, second = (e["who"] for e in rises)
    half = {"roman": 4, "nina": 5}
    hp_at = [{f["id"]: f["hp"] for f in e["state"]["figures"]} for e in rises]
    assert hp_at[0][first] == half[first] and hp_at[0][second] == 0
    assert hp_at[1][first] == half[first] and hp_at[1][second] == half[second]
