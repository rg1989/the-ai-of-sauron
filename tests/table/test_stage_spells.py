"""Spells at the table (docs/heroes.md sections 3 and 4): the beats of a cast (the save roll beat, a lasting spell's
feature cue, a Concentration save), rests give slots back (Arcane Recovery on a short one), the prepare command
during a long rest, and the DM is told what each hero can cast."""

import pytest

from game.dm.board_text import board_text
from game.rules import features, spellbook
from game.state.model import Fight
from game.table import stage_rest
from game.table.refusal import Refused
from tests.rules.boards import Dice
from tests.table.real_world import kinds_of, real_content, real_stage

HEROES = {"sister-marigold-sunbeam": "I19", "nina": "J23", "roman": "I21"}


def fighting(rng, first: str):
    stage = real_stage(rng, heroes=HEROES)
    order = [first] + [h for h in HEROES if h != first] + ["nib", "gorp"]
    stage.game.fight = Fight(order=order, move_left=6)
    return stage


def test_a_saving_throw_spell_is_a_roll_beat_of_who_saves_the_ability_the_total_and_the_dc():
    stage = fighting(Dice(5, 4), "sister-marigold-sunbeam")
    stage.attack("sister-marigold-sunbeam", "nib", "sacred-flame")
    events = stage.take()
    assert kinds_of(events)[:3] == ["roll", "attack", "hit"]
    roll = events[0]
    assert (roll["what"], roll["who"], roll["by"], roll["target"]) == ("save", "nib", "sister-marigold-sunbeam", "nib")
    assert (roll["ability"], roll["total"], roll["against"], roll["dc"], roll["ok"]) == ("dex", 6, "DC 13", 13, False)
    assert roll["damage"] == 5 and roll["half"] is False and roll["label"].startswith("Nib saves against")
    assert events[1]["use"] == "spell" and events[2]["damage"] == 5


def test_a_lasting_spell_lands_as_a_feature_cue_on_each_figure_it_reaches():
    stage = fighting(Dice(), "sister-marigold-sunbeam")
    stage.attack("sister-marigold-sunbeam", "nina", "bless")
    events = stage.take()
    assert kinds_of(events) == ["attack", "feature", "feature", "feature"]
    cue = events[1]
    assert cue["feature"] == "bless" and cue["name"] == "Bless" and cue["by"] == "sister-marigold-sunbeam"
    shown = next(f for f in cue["state"]["figures"] if f["id"] == cue["who"])
    assert shown["effects"][0]["spell"] == "bless"
    caster = next(f for f in events[-1]["state"]["figures"] if f["id"] == "sister-marigold-sunbeam")
    assert caster["concentrating"] == "bless" and caster["sheet"]["spellcasting"]["concentrating"] == "bless"


def test_a_concentration_save_is_a_roll_beat_of_its_own_with_the_state_when_it_is_lost():
    stage = fighting(Dice(20, 1, 1, 3, 1), "nib")
    stage.game.figures["sister-marigold-sunbeam"].concentrating = "bless"
    stage.game.figures["nina"].effects = [{"spell": "bless", "name": "Bless", "by": "sister-marigold-sunbeam",
                                           "kind": "bless", "die": "1d4", "lasts": "fight", "conc": True}]  # fmt: skip
    stage.game.figures["nib"].cell = (9, 19)
    stage.attack("nib", "sister-marigold-sunbeam", "claws")
    events = stage.take()
    save = next(e for e in events if e["kind"] == "roll" and e.get("concentration"))
    assert save["label"] == "Sister Marigold Sunbeam loses Concentration on Bless" and save["ok"] is False
    assert save["against"] == "DC 10" and "state" in save
    nina = next(f for f in save["state"]["figures"] if f["id"] == "nina")
    assert nina["effects"] == []


def test_a_long_rest_gives_the_slots_back_and_a_short_one_runs_arcane_recovery_once():
    stage = real_stage(heroes={"roman": "I21", "nina": "J23"})
    for fig in ("nib", "gorp"):
        stage.game.figures[fig].status = "caught"
    sheet = features.own(stage.game, real_content(), "roman")
    sheet["spent"] = {"slots": {"1": 2}}
    stage_rest.rest(stage, "short")
    beat = stage.take()[0]
    assert beat["notes"] == ["Roman: Arcane Recovery: a level 1 slot back"]
    assert spellbook.slots_left(real_content(), sheet) == {1: 1}
    stage_rest.end_rest(stage)
    stage_rest.rest(stage, "short")
    assert spellbook.slots_left(real_content(), sheet) == {1: 1} and "notes" not in stage.take()[1]
    stage_rest.end_rest(stage)
    stage_rest.rest(stage, "long")
    assert spellbook.slots_left(real_content(), sheet) == {1: 2}


def test_prepare_changes_the_prepared_spells_during_a_long_rest_by_the_book():
    stage = real_stage(heroes={"sister-marigold-sunbeam": "I21", "krug-fernhollow": "J23"})
    for fig in ("nib", "gorp"):
        stage.game.figures[fig].status = "caught"
    with pytest.raises(Refused, match="during a long rest"):
        stage_rest.prepare(stage, "sister-marigold-sunbeam", ["bless"])
    stage_rest.rest(stage, "long")
    with pytest.raises(Refused, match="prepares 4 spells"):
        stage_rest.prepare(stage, "sister-marigold-sunbeam", ["bless"])
    with pytest.raises(Refused, match="Bless is always prepared"):
        stage_rest.prepare(stage, "sister-marigold-sunbeam", ["bless", "cure-wounds", "bane", "command"])
    new = ["inflict-wounds", "cure-wounds", "bane", "command"]
    stage_rest.prepare(stage, "sister-marigold-sunbeam", new)
    assert stage.game.sheets["sister-marigold-sunbeam"]["spells"]["prepared"] == new
    assert kinds_of(stage.take())[-1] == "prepared"
    attacks = {a.id for a in stage.game.figures["sister-marigold-sunbeam"].attacks}
    assert "inflict-wounds" in attacks and "guiding-bolt" not in attacks
    with pytest.raises(Refused, match="one prepared spell a long rest"):
        stage_rest.prepare(stage, "krug-fernhollow", ["goodberry", "ensnaring-strike"])
    stage_rest.prepare(stage, "krug-fernhollow", ["cure-wounds", "goodberry"])


def test_the_dm_is_told_what_each_hero_can_cast_and_its_slots():
    stage = real_stage(heroes={"roman": "I21", "nina": "J23"})
    text = board_text(stage.game, real_content())
    roman = next(line for line in text.splitlines() if line.startswith("- Roman"))
    assert "Can cast (attack id): " in roman and "fire-bolt (cantrip)" in roman and "magic-missile (level 1)" in roman
    assert "spell slots left: level 1: 2." in roman


@pytest.fixture
def table(tmp_path):
    from tests.table.real_world import real_game
    from tests.table.tables import HOST, Echo, close, make_table

    made = make_table(tmp_path, brain=Echo())
    made.game = real_game({"roman": "I21", "nina": "J23"})
    made.subscribe(HOST)
    yield made
    close(made)


def test_the_attack_command_takes_a_slot_and_targets_and_prepare_is_a_command(table):
    from game.table.errors import Refused as Said
    from tests.table.tables import HOST

    with pytest.raises(Said, match="A slot is a spell level"):
        table.command(HOST, "attack", {"seat": 1, "attack": "magic-missile", "target": "gorp", "slot": "high"})
    with pytest.raises(Said, match="no level 2 spell slot"):
        table.command(HOST, "attack", {"seat": 1, "attack": "magic-missile", "target": "gorp", "slot": 2})
    with pytest.raises(Said, match="during a long rest"):
        table.command(HOST, "prepare", {"seat": 1, "spells": ["sleep"]})
