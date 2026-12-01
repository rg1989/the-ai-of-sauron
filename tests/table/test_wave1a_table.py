"""Wave 1A table bug-fix behaviour tests: creature hide.find after walk, refuge zone doors, concentration mid-event
state, end_turn screens wait, Work carry_owners, flee effective speed, stage_check saves, give/steal disarm & order,
and game.judged cleanup."""

import json
from dataclasses import replace

import pytest

from game.rules import features, spell_effects
from game.rules.sheets import refresh
from game.state.model import Attack, Fight, Held
from game.table import creatures, refuge, stage_check, stage_moves, stage_things
from game.table.director import Work
from game.table.errors import Refused
from game.table.identity import Player
from game.table.stagehand import Stagehand
from tests.rules.boards import Dice, cell, content, door, figure, game, person, zone
from tests.table.real_world import real_content, real_game
from tests.table.sorting_tables import OTHER, Sorts, close, says, sorting_table
from tests.table.test_commands import make_table

HOST = Player("host", "Host")


# --- 3 (table). creatures.turn runs hide.find after walk steps --------------------------------------------------


def test_creature_spots_hidden_hero_after_walking_around_corner():
    # Wall at B2 blocks sight from C1 to A3; once creature walks C1 -> B1 -> A1, it sees A3!
    z = zone(
        [
            "...",
            ".#.",
            "...",
        ]
    )
    hero = figure("roman", "A3", "hero", hp=20, max_hp=20, ac=10)
    foe = figure("nib", "C1", "foe", sight=5, cone=360, speed=4)
    g = game([hero, foe])
    g.fight = Fight(order=["nib", "roman"], move_left=4)
    g.fight.hidden.append("roman")
    c = content(z)
    stage = Stagehand(g, c, Dice(15, 3))

    class _FakeWork:
        def __init__(self, st):
            self.stage = st
            self.content = st.content

        @property
        def game(self):
            return self.stage.game

    facts, _ = creatures.turn(_FakeWork(stage), "nib")
    assert "roman" not in g.fight.hidden
    assert any("spotted" in f.lower() for f in facts)


# --- 5 (table). refuge switches doors_open cleanly --------------------------------------------------------------


def test_refuge_carried_switches_doors_open_to_refuge_zone():
    za = zone(["..+.."], zone_id="zone_a", doors=(door("door a", "C1"),))
    zb = zone(["..+.."], zone_id="zone_b", doors=(door("door b", "C1"),))
    hero = figure("roman", "A1", "hero", zone_id="zone_a", hp=1, max_hp=10)
    g = game([hero], zone_id="zone_a", zones_open=["zone_a", "zone_b"])
    g.doors_open = [cell("C1")]
    c = content(za, zb)
    c = replace(c, act=replace(c.act, refuge={"zone": "zone_b", "place": "door b", "line": "Back home."}))
    stage = Stagehand(g, c)
    refuge.carried(stage)
    assert g.zone == "zone_b"
    assert g.doors_open == []
    assert g.doors_open_by_zone["zone_a"] == [cell("C1")]


# --- 8. Concentration-lost roll beats use captured mid-event state ----------------------------------------------


def test_concentration_lost_roll_beat_uses_mid_event_state_in_attack_and_spell():
    c = real_content()
    # Spell path (stage_spell.py): 3 Scorching Rays on a concentrating target; ray 1 breaks conc at HP 26
    g2 = real_game({"roman": "I19", "nina": "B2"})
    g2.fight = Fight(order=["roman", "nib", "nina"], move_left=6)
    sheet = features.own(g2, c, "roman")
    sheet["level"] = 3
    sheet["spells"]["book"] = [*sheet["spells"]["book"], "scorching-ray"]
    sheet["spells"]["prepared"] = [*sheet["spells"]["prepared"], "scorching-ray"]
    refresh(g2, c, g2.figures["roman"])
    nib = g2.figures["nib"]
    nib.hp = nib.max_hp = 30
    nib.concentrating = "blur"
    spell_effects.add(g2, c, nib, {"spell": "blur", "name": "Blur", "by": "nib", "kind": "blur", "conc": True})
    # Ray 1: dis(15, 15) hit, damage 2+2=4 -> HP 26, conc save roll 2 (fail -> lost at HP 26!)
    # Ray 2: roll 15 hit, damage 2+2=4 -> HP 22
    # Ray 3: roll 15 hit, damage 2+2=4 -> HP 18
    stage = Stagehand(g2, c, Dice(15, 15, 2, 2, 2, 15, 2, 2, 15, 2, 2))
    stage.attack("roman", "nib", "scorching-ray")
    conc_beat = next(e for e in stage.events if e["kind"] == "roll" and e.get("concentration") == "blur")
    nib_at_conc = next(f for f in conc_beat["state"]["figures"] if f["id"] == "nib")
    assert nib_at_conc["hp"] == 26  # mid-event HP, NOT final HP 18!

    # Test weapon attack path (stage_attack.py): thrown dagger lands on ground AFTER concentration save
    g3 = real_game({"tansy-tumbletoe": "K21", "nina": "B2"})
    g3.fight = Fight(order=["tansy-tumbletoe", "nib", "nina"], move_left=6)
    nib3 = g3.figures["nib"]
    nib3.cell = cell("K23")
    nib3.hp = nib3.max_hp = 30
    nib3.concentrating = "blur"
    spell_effects.add(g3, c, nib3, {"spell": "blur", "name": "Blur", "by": "nib", "kind": "blur", "conc": True})
    # Throw dagger: dis(15, 15) hit, damage 4 -> conc save roll 2 (fails!) -> THEN hand.throw puts dagger on ground!
    stage3 = Stagehand(g3, c, Dice(15, 15, 4, 2))
    stage3.attack("tansy-tumbletoe", "nib", "dagger-thrown")
    conc_beat3 = next(e for e in stage3.events if e["kind"] == "roll" and e.get("concentration") == "blur")
    assert any(item.item == "dagger" for item in g3.ground)  # dagger landed on ground at end
    assert not any(item["item"] == "dagger" for item in conc_beat3["state"]["ground"])  # NOT yet on ground at conc!


# --- 9b. end_turn refused during screens wait -------------------------------------------------------------------


def test_end_turn_refused_while_floor_waits_for_screens(tmp_path):
    table = make_table(tmp_path)
    try:
        table.game = real_game()
        table.game.fight = Fight(order=["roman", "nina", "nib"], move_left=6)
        table.floor.reply_done(last_seq=5, voiced_ms=1000, owners_online={"host": "Host"}, now=0.0)
        assert not table.director.busy() and table.floor.reason == "screens"
        with pytest.raises(Refused) as err:
            table.command(HOST, "end_turn", {"seat": 1})
        assert "still listening" in err.value.reason
    finally:
        table.stop()


# --- 9c. Work._view() and Work.publish() sync heat, host, and owner_name ----------------------------------------


def test_work_view_and_publish_carry_owners_heat_host_and_owner_name(tmp_path):
    table = make_table(tmp_path)
    try:
        table.game = real_game()
        work = Work(table, table.generation)
        with table.lock:
            table.game.heat = "warm"
            table.game.host = "p2"
            table.game.seats[0].owner_name = "Alice"
        snap = work._view(work.stage.game)
        assert snap["host"] == "p2"
        assert snap["seats"][0]["owner_name"] == "Alice"
        assert work.stage.game.heat == "warm"

        with table.lock:
            table.game.heat = "explicit"
            table.game.seats[0].owner_name = "Bob"
        work.publish()
        assert work.stage.game.heat == "explicit"
        assert work.stage.game.seats[0].owner_name == "Bob"
    finally:
        table.stop()


# --- 9e (table). stage_moves.flee uses Slow/Frost effective speed -----------------------------------------------


def test_stage_moves_flee_respects_slow_and_frost():
    z = zone([".........."], zone_id="yard")
    flee_rule = {"when": "hurt", "to": "J1", "exit": "J1", "then": {"zone": "other", "cell": "A1"}}
    hero = figure("roman", "A1", "hero", zone_id="yard")
    foe = figure("nib", "B1", "foe", zone_id="yard", hp=2, max_hp=10, speed=4)
    g = game([hero, foe], zone_id="yard")
    g.fight = Fight(order=["nib", "roman"], move_left=2)
    g.fight.slowed["nib"] = "roman"
    c = content(z, people=[person("nib", "B1", "yard", flees=flee_rule)])
    stage = Stagehand(g, c)
    stage_moves.flee(stage, "nib")
    # Speed 4 - 2 (slow) = 2 -> dash 4 squares from B1 (1,0) -> F1 (5,0)
    assert foe.cell == cell("F1")


# --- 9f. stage_check delegates saving throws to saves.save ------------------------------------------------------


def test_stage_check_saving_throw_applies_bless_dodge_and_creature_kind_saves():
    g = real_game({"roman": "I19", "nina": "B2"})
    c = real_content()
    g.fight = Fight(order=["roman", "nib"], move_left=6)
    roman = g.figures["roman"]
    # Give Roman Bless (+1d4) and Dodge (advantage on Dex saves)
    spell_effects.add(g, c, roman, {"spell": "bless", "name": "Bless", "by": "nina", "kind": "bless", "die": "1d4"})
    g.fight.dodging.append("roman")
    # Advantage rolls (4, 14) -> 14, Bless 1d4 rolls 3
    stage = Stagehand(g, c, Dice(4, 14, 3))
    ok, text = stage_check.rolled(stage, "roman", "dex save", 15, "fire trap")
    roll_event = stage.events[-1]
    assert ok and "Dodging: advantage" in roll_event["notes"]
    assert "Bless: +3" in roll_event["notes"]

    # Creature with kind saves bonus in kinds.json
    c2 = replace(c, kinds={**c.kinds, "kobold": {**c.kinds["kobold"], "saves": {"dex": 5}}})
    stage2 = Stagehand(g, c2, Dice(10))
    ok2, _ = stage_check.rolled(stage2, "nib", "dexterity saving throw", 15)
    assert ok2 and stage2.events[-1]["bonus"] == 5


# --- 9h (table). stage_things.give disarms NPC and stolen=True checks pack -> stock -> unarmed holds ------------


def test_stage_things_give_disarms_npc_and_steal_uses_pack_stock_unarmed_order():
    g = real_game({"roman": "I19", "nina": "B2"})
    c = real_content()
    axe = Attack(id="greataxe", name="greataxe", to_hit=5, damage="1d12+3", reach=1, kind="melee", use="blade")
    npc = figure("bartos", "I20", "neutral", zone_id=g.zone, attacks=[axe], holds={"right": Held("greataxe")})
    g.figures["bartos"] = npc
    stage = Stagehand(g, c)
    stage_things.give(stage, "greataxe", "bartos", "roman")
    assert npc.attacks[0].id == "unarmed-strike"

    # Stealing an item held as a weapon AND in stock takes from stock, NOT the held weapon!
    merchant = figure("milo", "I20", "neutral", zone_id=g.zone, holds={"right": Held("dagger")})
    g.figures["milo"] = merchant
    milo_person = replace(person("milo", "I20", g.zone), stock=("dagger",), side="neutral")
    c2 = replace(c, act=replace(c.act, people={**c.act.people, "milo": milo_person}))
    stage2 = Stagehand(g, c2)
    stage_things.give(stage2, "dagger", "milo", "roman", stolen=True)
    # Milo MUST still hold his dagger in right hand!
    assert "right" in merchant.holds and merchant.holds["right"].item == "dagger"


# --- 9n. game.judged cleared before publish and never leaks into table.game or saves/current.json ---------------


def test_judged_is_cleared_before_publish_and_never_leaks_to_table_or_save(tmp_path):
    decider = Sorts(OTHER, fooling=[2.0])
    table, _, _ = sorting_table(tmp_path, decider)
    try:
        says(table, "I fart loudly at the kobolds and demand they call me Emperor Pudding")
        assert table.game.judged is None
        saved = json.loads(table.save_path.read_text(encoding="utf-8"))
        assert saved["judged"] is None
    finally:
        close(table)
