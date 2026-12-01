"""The DM's move act (a basic move for the hero whose player said it: "I dodge", "I hide behind the cart") and its
ready replies (docs/action-panel.md section 2): 0 to 4 short lines from the reply, each linted like a narrator line;
a refused one is dropped, never repaired. Real content: Roman and Nina beside Nib and Gorp in Well Lane."""

import pytest

from game.dm import acts
from game.dm.acts.base import Ctx
from game.dm.fake import FakeBrain
from game.dm.replies import MAX_LENGTH, MAX_REPLIES, kept, wanted
from game.dm.turn import answer
from game.rules import fight
from game.state.model import Fight
from game.table.refusal import Refused
from tests.table.real_world import real_content, real_stage


def fighting():
    stage = real_stage(heroes={"roman": "L23", "nina": "J23"})
    stage.game.fight = Fight(order=["roman", "nina", "nib", "gorp"])
    fight.begin_turn(stage.game)
    return stage


def test_the_move_act_dodges_for_the_hero_whose_player_spoke():
    stage = fighting()
    ctx = Ctx(hero="roman", said="I dodge!")
    acts.apply(stage, "move", {"who": "roman", "move": "dodge"}, ctx)
    assert stage.game.fight.dodging == ["roman"] and stage.game.fight.action_used


def test_the_move_act_helps_against_a_target():
    stage = fighting()
    acts.apply(stage, "move", {"who": "roman", "move": "help", "target": "nib"}, Ctx(hero="roman", said="I help"))
    assert stage.game.fight.helped == {"nib": "roman"}


def test_the_move_act_is_refused_for_another_hero_and_outside_a_fight():
    stage = fighting()
    with pytest.raises(Refused, match="Only Roman acts now"):
        acts.apply(stage, "move", {"who": "nina", "move": "dodge"}, Ctx(hero="roman", said="I dodge"))
    calm = real_stage()
    with pytest.raises(Refused, match="Only in a fight."):
        acts.apply(calm, "move", {"who": "roman", "move": "dodge"}, Ctx(hero="roman", said="I dodge"))


def test_a_shove_outside_a_fight_needs_the_player_to_say_it():
    """A shout is talk: the move act opens no fight the player never declared (as the attack act)."""
    calm = real_stage(heroes={"roman": "L23", "nina": "B2"})
    shove = {"who": "roman", "move": "shove", "target": "nib"}
    with pytest.raises(Refused, match="the player did not say they shove"):
        acts.apply(calm, "move", shove, Ctx(hero="roman", said="Oi! Drop those pies!"))
    assert calm.game.fight is None and calm.events == []
    acts.apply(calm, "move", shove, Ctx(hero="roman", said="I push Nib away from the cart."))
    assert calm.game.fight is not None and calm.game.fight.action_used


def test_a_shove_in_a_fight_needs_no_declared_words():
    stage = fighting()
    shove = {"who": "roman", "move": "shove", "target": "nib"}
    acts.apply(stage, "move", shove, Ctx(hero="roman", said="Get away from my pies!"))
    assert stage.game.fight.action_used


def test_the_replies_wanted_are_short_distinct_lines_at_most_four():
    raw = {
        "replies": [" Draw my staff ", "Draw my staff", 7, "", "x" * 61, "Ask Nib about the pie", "Run", "Hide", "Sing"]
    }
    assert wanted(raw) == ["Draw my staff", "Ask Nib about the pie", "Run", "Hide"]
    assert len(wanted(raw)) == MAX_REPLIES
    assert wanted({"steps": []}) == [] and wanted("nonsense") == []


def test_a_reply_naming_someone_the_board_cannot_show_is_dropped():
    stage = real_stage()
    raw = {"replies": ["Ask Nib about the pie", "Ask Snikk about the toll bridge"]}
    assert kept(raw, stage.game, real_content()) == ["Ask Nib about the pie"]


def test_replies_asking_about_known_act_npcs_or_for_items_are_kept():
    stage = real_stage()
    raw = {
        "replies": [
            "Ask about Snikk",
            "Ask Nib about Snikk",
            "Ask for the key",
            "Draw my sword",
        ]
    }
    assert kept(raw, stage.game, real_content()) == [
        "Ask about Snikk",
        "Ask Nib about Snikk",
        "Ask for the key",
    ]


def test_bonus_action_move_does_not_burn_main_action_when_llm_sets_uses_action():
    stage = fighting()
    # Give Roman cunning-action so cunning-disengage is allowed on his turn
    stage.game.sheets["roman"] = {**stage.content.heroes["roman"], "features": ["cunning-action"]}
    brain = FakeBrain(
        {
            "steps": [
                {"do": {"act": "move", "who": "roman", "move": "cunning-disengage"}},
                {"say": {"by": "narrator", "text": "Roman slips back cleanly.", "mood": ""}},
            ],
            "uses_action": True,
        }
    )
    out = answer(stage, real_content(), brain, "roman", "I use cunning disengage!")
    assert stage.game.fight.bonus_used is True
    assert stage.game.fight.action_used is False
    assert out.used_action is False


def test_an_answer_keeps_its_replies_and_the_next_one_without_empties_them():
    stage = real_stage()
    line = {"say": {"by": "nib", "text": "Nobody saw anything!", "mood": "squeaky"}}
    brain = FakeBrain(
        {"steps": [line], "uses_action": False, "replies": ["Ask Nib about the pie", "Back away slowly"]},
        {"steps": [line], "uses_action": False},
    )
    answer(stage, real_content(), brain, "roman", "Who goes there?")
    assert stage.game.replies == ["Ask Nib about the pie", "Back away slowly"]
    answer(stage, real_content(), brain, "roman", "Hello?")
    assert stage.game.replies == []


def test_the_reply_shape_the_dm_is_shown_holds_the_replies():
    """The owner, 2026-11-23, in Karnholt: "I don't even get options". The shape named only steps and uses_action
    and GLM sent no replies at all; the shape itself now holds them."""
    from game.dm.prompt import contract

    text = contract(real_content())
    assert '"replies": [' in text.splitlines()[0]
    assert f"each under {MAX_LENGTH} characters" in " ".join(text.split())  # longer ones are dropped
    assert "at least one moves an open quest on" in " ".join(text.split())  # never left with nothing to do
