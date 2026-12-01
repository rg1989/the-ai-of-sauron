"""Holy water has a rule (churchyard notes: "it burns only in words"). An item may say in its stats what it does
when thrown at a figure: `"thrown_at": {"tags": [...], "damage", "type", "range"}`; a hero who holds or carries
it has an attack with it, its id the item's own (a ranged attack, Dexterity and proficiency), the damage lands
only on a figure whose kind carries one of the tags (a kind's `"tags": ["undead"]`), and the flask is used up, hit
or miss. The item `holy-water`: 2d8 radiant to a fiend or an undead, 20 feet (SRD 5.2.1 Holy Water)."""

import json

from game.rules.attack import resolve
from game.rules.grid import parse_cell
from game.rules.sheets import refresh
from game.state.model import Held
from tests.table.real_world import ROOT
from tests.table.test_kind_worlds_play import stage_of


class High:
    def randint(self, low, high):
        return high


class Low:
    def randint(self, low, high):
        return low


def krug_with_water(at="Y13"):
    stage = stage_of(ROOT, "the-invitation", "churchyard", {"krug-fernhollow": at})
    krug = stage.game.figures["krug-fernhollow"]
    krug.holds["left"] = Held("holy-water")
    refresh(stage.game, stage.content, krug)
    return stage, krug


def test_a_hero_with_holy_water_can_throw_it():
    stage, krug = krug_with_water()
    flask = next(a for a in krug.attacks if a.id == "holy-water")
    assert (flask.name, flask.to_hit, flask.damage, flask.type) == ("holy water", 5, "2d8", "radiant")
    assert (flask.kind, flask.range) == ("ranged", 4)


def test_thrown_at_the_dead_it_burns_and_is_used_up():
    stage, krug = krug_with_water()
    result = resolve(stage.game, stage.content, "krug-fernhollow", "anselm", "holy-water", High())
    assert result["hit"] and result["damage"] > 0 and result["made"].type == "radiant"
    assert "left" not in krug.holds and all(a.id != "holy-water" for a in krug.attacks)
    assert not any(g.item == "holy-water" for g in stage.game.ground)


def test_thrown_at_a_wolf_it_does_no_harm_and_is_used_up_too():
    stage, krug = krug_with_water("AG13")
    wolf = stage.game.figures["wolf-grey"]
    before = wolf.hp
    result = resolve(stage.game, stage.content, "krug-fernhollow", "wolf-grey", "holy-water", High())
    assert result["hit"] and result["damage"] == 0 and wolf.hp == before
    assert any("does not burn" in note for note in result["notes"])
    assert "left" not in krug.holds


def test_a_miss_spends_the_flask():
    stage, krug = krug_with_water()
    result = resolve(stage.game, stage.content, "krug-fernhollow", "anselm", "holy-water", Low())
    assert not result["hit"] and "left" not in krug.holds


def test_a_flask_in_the_pack_is_thrown_from_it():
    stage = stage_of(ROOT, "the-invitation", "churchyard", {"krug-fernhollow": "Y13"})
    krug = stage.game.figures["krug-fernhollow"]
    krug.pack.append(Held("holy-water"))
    refresh(stage.game, stage.content, krug)
    resolve(stage.game, stage.content, "krug-fernhollow", "anselm", "holy-water", High())
    assert not any(h.item == "holy-water" for h in krug.pack)


def test_the_real_catalogue_tags_the_dead_and_gives_holy_water_its_numbers():
    kinds = json.loads((ROOT / "catalog" / "kinds.json").read_text())
    for kind in ("risen-dead", "risen-pale", "grave-brute", "night-bride"):
        assert "undead" in kinds[kind]["tags"], kind
    assert not any("tags" in kinds[k] for k in ("kobold", "wolf", "pack-leader"))
    items = json.loads((ROOT / "catalog" / "items.json").read_text())
    assert items["holy-water"]["stats"] == {
        "thrown_at": {"tags": ["fiend", "undead"], "damage": "2d8", "type": "radiant", "range": 4}
    }


def test_the_anselm_cell_is_in_range():
    stage, _ = krug_with_water()
    assert stage.game.figures["anselm"].cell == parse_cell("V13")


def test_the_attack_has_the_items_own_id_so_the_dm_names_one_thing():
    """The final play: the DM asked for "holy-water" and the attack was "holy-water-flask", so a dagger was rolled
    and the flask stayed in the pack."""
    stage, krug = krug_with_water()
    ids = [a.id for a in krug.attacks]
    assert "holy-water" in ids and "holy-water-flask" not in ids
    stage.attack("krug-fernhollow", "anselm", "holy-water")
    assert "left" not in krug.holds and all(a.id != "holy-water" for a in krug.attacks)
