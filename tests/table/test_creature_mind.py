"""A creature's turn asks the decider whom it goes for (docs/decisions.md section 3): one clef ask among the heroes it
can strike this turn (and flee, only when its rule fires); one option, no decider or a failed ask: today's plan.

Real content: Nib (K23) and Gorp (M24) at Well Lane, Roman (L23) and Nina (J23) both beside Nib.
"""

import random

from game.decide.fake import FakeDecider
from game.rules import tactics
from game.rules.grid import parse_cell
from game.state.model import Fight
from game.table import creature_mind, creatures
from game.table.stagehand import Stagehand
from tests.table.real_world import real_content, real_game


class Job:
    """The part of a director Work that creatures.turn uses, with the table's decider on its stage."""

    def __init__(self, game, decider=None):
        self.content = real_content()
        self.stage = Stagehand(game, self.content, random.Random(5))
        self.stage.decider = decider

    @property
    def game(self):
        return self.stage.game


def choice(option: str) -> dict:
    return {"type": "choice", "choice": option, "probabilities": {option: 1.0}, "confidence": 0.9}


def lane_fight():
    game = real_game()
    game.fight = Fight(order=["nib", "roman", "nina", "gorp"], move_left=6)
    return game


def attacked(job) -> list[str]:
    return [e["target"] for e in job.stage.take() if e.get("kind") == "cue" and e.get("cue") == "attack"]


def test_nib_asks_clef_whom_to_attack_among_the_heroes_beside_him():
    fake = FakeDecider({"turn": choice("nina")})
    job = Job(lane_fight(), fake)
    assert creature_mind.prefer(job, "nib") == "nina"
    [(model, state, questions)] = fake.calls
    assert model == "clef"
    asked = questions["turn"]
    assert asked["type"] == "choice" and set(asked["criteria"]) == {"roman", "nina"}
    roman = job.game.figures["roman"]
    assert asked["criteria"]["roman"].startswith(f"attack Roman ({roman.hp} of {roman.max_hp} hp, 1 square away")
    assert "Nib" in state and "Head of Pie Acquisitions" in state and "Roman" in state and "Gorp" in state


def test_the_pick_is_the_target_of_the_turn():
    for target in ("roman", "nina"):
        job = Job(lane_fight(), FakeDecider({"turn": choice(target)}))
        creatures.turn(job, "nib")
        assert attacked(job) == [target]


def test_no_decider_or_a_failed_ask_keeps_todays_plan():
    planned = tactics.plan(lane_fight(), real_content(), "nib")
    for decider in (None, FakeDecider(), FakeDecider(RuntimeError("down")), FakeDecider({"turn": choice("bogus")})):
        job = Job(lane_fight(), decider)
        assert creature_mind.prefer(job, "nib") is None
        creatures.turn(job, "nib")
        assert attacked(job) == [planned[0][1]]


def test_one_option_means_no_ask():
    game = lane_fight()
    game.figures["nina"].cell = parse_cell("C3")  # far off: only Roman is in reach, and Nib's friend stands
    fake = FakeDecider()
    job = Job(game, fake)
    assert creature_mind.prefer(job, "nib") is None
    assert fake.calls == []


def test_a_story_flee_always_runs_and_is_never_asked():
    # the owner: "we don't change the story"; in the lead's playthrough Gorp chose to fight on (0.88) and never fled
    # down the well, the beat that leads the heroes to the Underburrow
    game = lane_fight()
    game.figures["gorp"].status = "caught"  # Nib is alone: his flee rule fires
    fake = FakeDecider({"turn": choice("roman")})
    job = Job(game, fake)
    assert creature_mind.prefer(job, "nib") is None
    assert fake.calls == []
    creatures.turn(job, "nib")
    assert attacked(job) == []
    assert job.game.figures["nib"].cell != parse_cell("K23")


def test_flee_is_never_an_option_to_choose():
    friend = FakeDecider({"turn": choice("roman")})
    creature_mind.prefer(Job(lane_fight(), friend), "nib")
    assert set(friend.calls[0][2]["turn"]["criteria"]) == {"roman", "nina"}
