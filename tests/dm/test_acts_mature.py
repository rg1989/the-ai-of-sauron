"""The DM's two acts of a mature act (docs/notes/mature.md, points 5 and 6), on the real Dappled Downs rated mature
(tests/table/mature_act.py: Maple and the mayor can be courted).

- bond {hero, person, to}: one step up or down the ladder stranger, warm, close, lover; one quiet state beat with
  the calm note every screen shows ("Maple Crumbsworth warms to Roman"). Refused with the reason: an act with no
  rating, a person with no romance, a step of more than one, the two not in the same zone, a fight.
- interlude {hero, with, card?}: only in a mature act, outside a fight, for the speaking player's hero, with people
  here who are lover with that hero (close is not enough since the final play of The Invitation); one state beat
  opens it (the card) and one closes it.
"""

import pytest

from game.dm import acts
from game.dm.acts.base import Ctx
from game.state import romance
from game.state.model import Fight
from game.table import stage_romance
from game.table.refusal import Refused
from tests.table.mature_act import mature_stage
from tests.table.real_world import real_stage


def act(stage, name, fields, hero="roman", said="I smile at her.") -> Ctx:
    ctx = Ctx(hero=hero, said=said)
    acts.apply(stage, name, fields, ctx)
    return ctx


def refusal(stage, name, fields, **ctx) -> str:
    with pytest.raises(Refused) as refused:
        act(stage, name, fields, **ctx)
    return refused.value.reason


def bonded(level: str, person: str = "maple", hero: str = "roman"):
    stage = mature_stage()
    romance.set_bond(stage.game, hero, person, level)
    return stage


# --- bond ----------------------------------------------------------------------------------------------------------


def test_a_plain_act_has_no_bonds():
    stage = real_stage()
    why = refusal(stage, "bond", {"hero": "roman", "person": "maple", "to": "warm"})
    assert why == "Bonds belong to a mature story: leave bond out."


def test_a_bond_moves_one_step_with_its_note():
    stage = mature_stage()
    act(stage, "bond", {"hero": "roman", "person": "maple", "to": "warm"})
    assert romance.bond_of(stage.game, "roman", "maple") == "warm"
    beat = stage.take()[-1]
    assert beat["kind"] == "state" and beat["what"] == "bond"
    assert (beat["hero"], beat["person"], beat["bond"]) == ("roman", "maple", "warm")
    assert beat["notes"] == ["Maple Crumbsworth warms to Roman"]
    assert beat["state"]["mature"]["bonds"] == {"maple": {"roman": "warm"}}


def test_each_step_has_its_words():
    for before, to, words in (
        ("warm", "close", "Maple Crumbsworth grows close to Roman"),
        ("close", "lover", "Maple Crumbsworth and Roman are lovers"),
        ("lover", "close", "Maple Crumbsworth cools toward Roman"),
        ("warm", "stranger", "Maple Crumbsworth cools toward Roman"),
    ):
        stage = bonded(before)
        act(stage, "bond", {"hero": "roman", "person": "maple", "to": to})
        assert stage.take()[-1]["notes"] == [words]


def test_a_bond_moves_only_one_step():
    why = refusal(mature_stage(), "bond", {"hero": "roman", "person": "maple", "to": "lover"})
    assert why == "A bond moves one step at a time: Maple Crumbsworth is a stranger to Roman; use warm."


def test_the_same_bond_again_is_refused():
    why = refusal(bonded("warm"), "bond", {"hero": "roman", "person": "maple", "to": "warm"})
    assert why == "Maple Crumbsworth is warm with Roman already: leave bond out."


def test_a_person_with_no_romance_has_no_bond():
    why = refusal(mature_stage(), "bond", {"hero": "roman", "person": "granny", "to": "warm"})
    assert why == "Granny Bramblewick has no romance in this story: only a person with one (THE ROMANCES) has a bond."


def test_the_two_must_be_in_the_same_zone():
    stage = mature_stage()
    stage.game.figures["maple"].zone = "underburrow"
    why = refusal(stage, "bond", {"hero": "roman", "person": "maple", "to": "warm"})
    assert why == "Maple Crumbsworth and Roman are not in the same place: a bond moves face to face."


def test_no_bond_moves_in_a_fight():
    stage = mature_stage()
    stage.game.fight = Fight(order=["roman", "nib"])
    why = refusal(stage, "bond", {"hero": "roman", "person": "maple", "to": "warm"})
    assert why == "Not in a fight: bonds move once it is over."


def test_a_bond_names_a_hero_and_a_known_level():
    stage = mature_stage()
    assert refusal(stage, "bond", {"hero": "mayor", "person": "maple", "to": "warm"}) == (
        "'mayor' is not a hero: hero is a hero's id from the BOARD."
    )
    assert refusal(stage, "bond", {"hero": "roman", "person": "maple", "to": "smitten"}) == (
        "to is stranger, warm, close or lover."
    )


# --- interlude -----------------------------------------------------------------------------------------------------


def test_a_plain_act_has_no_interlude():
    why = refusal(real_stage(), "interlude", {"hero": "roman", "with": ["maple"]})
    assert why == "An interlude belongs to a mature story: leave interlude out."


def test_an_interlude_opens_with_its_card():
    stage = bonded("lover")
    act(stage, "interlude", {"hero": "roman", "with": ["maple"]})
    assert stage.game.interlude == {"hero": "roman", "with": ["maple"], "card": "interlude-inn-room"}
    beat = stage.take()[-1]
    assert beat["what"] == "interlude" and beat["on"] is True and beat["card"] == "interlude-inn-room"
    assert beat["state"]["mature"]["interlude"]["card"].endswith("/interlude-inn-room.jpg")
    assert beat["state"]["music_scene"] == {"place": "themes", "mood": "romance"}


def test_an_interlude_may_be_with_several_and_name_another_card():
    stage = bonded("lover")
    romance.set_bond(stage.game, "roman", "mayor", "lover")
    act(stage, "interlude", {"hero": "roman", "with": ["maple", "mayor"], "card": "interlude-hall"})
    assert stage.game.interlude == {"hero": "roman", "with": ["maple", "mayor"], "card": "interlude-hall"}


def test_an_interlude_needs_lover():
    why = refusal(bonded("warm"), "interlude", {"hero": "roman", "with": ["maple"]})
    assert why == "Maple Crumbsworth is only warm with Roman: an interlude needs lover (bond first)."
    why = refusal(bonded("close"), "interlude", {"hero": "roman", "with": ["maple"]})
    assert why == "Maple Crumbsworth is only close with Roman: an interlude needs lover (bond first)."


def test_an_interlude_is_with_people_here():
    stage = bonded("lover")
    stage.game.figures["maple"].zone = "underburrow"
    why = refusal(stage, "interlude", {"hero": "roman", "with": ["maple"]})
    assert why.startswith("'maple' is not on the BOARD")


def test_an_interlude_is_never_with_a_hero():
    why = refusal(bonded("lover"), "interlude", {"hero": "roman", "with": ["nina"]})
    assert why == "Nina is a hero: their player plays them; an interlude is with people of the story."


def test_an_interlude_is_for_the_speaking_player_s_hero():
    why = refusal(bonded("lover", hero="nina"), "interlude", {"hero": "nina", "with": ["maple"]})
    assert why == "Nina has an interlude only when their player says so: only Roman's player spoke."


def test_no_interlude_in_a_fight():
    stage = bonded("lover")
    stage.game.fight = Fight(order=["roman", "nib"])
    assert refusal(stage, "interlude", {"hero": "roman", "with": ["maple"]}) == "Not in a fight."


def test_an_unknown_card_is_refused():
    why = refusal(bonded("lover"), "interlude", {"hero": "roman", "with": ["maple"], "card": "interlude-attic"})
    assert why == "There is no interlude card 'interlude-attic': use interlude-hall or interlude-inn-room."


def test_a_player_s_stop_opens_no_interlude():
    for said in ("Stop.", "No, I don't want this.", "Let's change the subject.", "enough"):
        why = refusal(bonded("lover"), "interlude", {"hero": "roman", "with": ["maple"]}, said=said)
        assert why == "The player said no: open no interlude; end the scene at once, without comment.", said


def test_one_interlude_at_a_time():
    stage = bonded("lover")
    act(stage, "interlude", {"hero": "roman", "with": ["maple"]})
    assert refusal(stage, "interlude", {"hero": "roman", "with": ["maple"]}) == "An interlude is open already."


def test_closing_an_interlude_is_one_beat_and_nothing_when_none_is_open():
    stage = bonded("lover")
    stage_romance.close_interlude(stage)
    assert stage.take() == []
    act(stage, "interlude", {"hero": "roman", "with": ["maple"]})
    stage.take()
    stage_romance.close_interlude(stage)
    beat = stage.take()[-1]
    assert beat["what"] == "interlude" and beat["on"] is False and stage.game.interlude is None
    assert beat["state"]["mature"]["interlude"] is None and beat["state"]["music_scene"] is None
