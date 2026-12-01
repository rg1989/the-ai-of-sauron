"""The acts registry (docs/integration.md section 5): one module per action, each one Act(name, fields, doc, apply);
the reply check and the prompt's contract text are built from it."""

import pytest

from game.dm import acts
from game.dm.acts.base import Act, Ctx, Field
from game.table.refusal import Refused
from tests.table.real_world import real_stage

NAMES = [
    "walk", "spawn", "give", "drop", "pick_up", "equip", "stow", "attack", "move", "check", "steal", "fight", "catch",
    "flee", "join_party", "leave_party", "travel", "unlock", "rest", "quest", "bond",
    "interlude", "emote", "end_turn",
]  # fmt: skip


def test_every_action_is_one_act_in_the_registry_in_the_contract_order():
    assert list(acts.ACTS) == NAMES
    for name, act in acts.ACTS.items():
        assert isinstance(act, Act) and act.name == name
        assert act.doc and callable(act.apply)
        assert all(isinstance(f, Field) and f.help for f in act.fields)


def test_required_and_optional_fields_come_from_the_acts():
    assert acts.required("walk") == ("who", "to")
    assert acts.required("spawn") == ("kind", "name", "near", "side")
    assert acts.optional("spawn") == ("holds",)
    assert acts.optional("attack") == ("attack",)
    assert acts.required("steal") == ("who", "from") and acts.optional("steal") == ("item",)
    assert acts.required("end_turn") == ()


def test_field_kinds_are_known_for_the_reply_check():
    kinds = acts.field_kinds()
    assert kinds["dc"] == "int" and kinds["with"] == "list" and kinds["who"] == "text"
    assert acts.choices() == {
        "side": ("friend", "foe", "neutral"),
        "slot": ("right", "left", "body"),
        "how": ("beat", "befriend", "trick"),
        "rest": ("short", "long"),
        "state": ("open", "done"),
        "move": (
            "dash",
            "disengage",
            "dodge",
            "hide",
            "help",
            "shove",
            "cunning-dash",
            "cunning-disengage",
            "cunning-hide",
        ),
    }


def test_the_contract_text_lists_every_act_with_its_fields_and_rule():
    text = acts.contract_text()
    for name in NAMES:
        assert f"- {name} " in text
    assert "- spawn {kind, name, near, side, holds?}:" in text
    assert "- end_turn {}:" in text


def test_the_contract_text_takes_an_act_s_own_words_and_leaves_out_what_it_does_not_offer():
    text = acts.contract_text({"catch": "lay it to rest."}, skip=("quest",))
    assert "- catch {who, how}: lay it to rest." in text and "- quest {" not in text


def test_an_unknown_act_is_refused():
    with pytest.raises(Refused, match="unknown act"):
        acts.apply(real_stage(), "teleport", {}, Ctx(hero="roman"))
