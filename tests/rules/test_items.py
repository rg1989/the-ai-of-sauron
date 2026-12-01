from game.rules import items
from game.rules.catch import catch
from game.state.model import GroundItem, Held
from tests.rules.boards import cell, content, figure, game, pies


def kobold_and_hero():
    nib = figure("nib", "C3", side="foe", holds=pies(), kind="kobold")
    roman = figure("roman", "D3")
    return game([roman, nib]), nib, roman


def test_drop_puts_the_item_on_the_figures_square():
    g, nib, _ = kobold_and_hero()
    lying = items.drop(g, "nib", "right")
    assert lying == GroundItem(id="g1", item="pie", zone="yard", cell=cell("C3"), skin="pie-berry")
    assert g.ground == [lying]
    assert "right" not in nib.holds


def test_ground_ids_count_up_and_are_never_reused():
    g, _, _ = kobold_and_hero()
    first = items.drop(g, "nib", "right")
    items.pick_up(g, "roman", first.id)
    second = items.drop(g, "nib", "left")
    assert (first.id, second.id) == ("g1", "g2")


def test_an_empty_hand_drops_nothing():
    g, _, roman = kobold_and_hero()
    assert items.drop(g, "roman", "left") == "Roman holds nothing in the left hand."


def test_pick_up_within_one_square_into_a_free_hand():
    g, _, roman = kobold_and_hero()
    lying = items.drop(g, "nib", "right")
    assert items.pick_up(g, "roman", lying.id) == ("right", Held("pie", "pie-berry"))
    assert roman.holds["right"] == Held("pie", "pie-berry")
    assert g.ground == []


def test_pick_up_too_far_or_with_full_hands_is_refused():
    g, _, roman = kobold_and_hero()
    lying = items.drop(g, "nib", "right")
    roman.cell = cell("F3")
    assert items.pick_up(g, "roman", lying.id) == "The pie is too far away to pick up."
    roman.cell = cell("D3")
    roman.holds = {"right": Held("quarterstaff"), "left": Held("pie")}
    assert items.pick_up(g, "roman", lying.id) == "Roman's hands are full."
    assert items.pick_up(g, "roman", "g9") == "There is no such thing on the ground here."


def test_give_hands_an_item_to_someone_beside():
    g, nib, roman = kobold_and_hero()
    assert items.give(g, "nib", "roman", "left") == ("right", Held("pie"))
    assert "left" not in nib.holds
    assert roman.holds["right"] == Held("pie")


def test_give_needs_the_item_a_free_hand_and_nearness():
    g, nib, roman = kobold_and_hero()
    assert items.give(g, "roman", "nib", "right") == "Roman holds nothing in the right hand."
    assert items.give(g, "nib", "nib", "right") == "Nib cannot give something to themself."
    roman.cell = cell("H3")
    assert items.give(g, "nib", "roman", "right") == "Roman is too far away to take it."
    roman.cell = cell("D3")
    roman.holds = {"right": Held("staff"), "left": Held("pie")}
    assert items.give(g, "nib", "roman", "right") == "Roman's hands are full."


def test_a_caught_creature_drops_everything_and_its_page_comes_home():
    g, nib, _ = kobold_and_hero()
    events = catch(g, content(), "nib")
    assert events == [("drop", "g1"), ("drop", "g2"), ("caught", "nib")]
    assert nib.status == "caught"
    assert nib.holds == {}
    assert [x.cell for x in g.ground] == [cell("C3"), cell("C3")]
    assert g.pages == ["kobold"]


def test_a_page_comes_home_once():
    gorp = figure("gorp", "A1", side="foe", kind="kobold")
    g, _, _ = kobold_and_hero()
    g.figures["gorp"] = gorp
    catch(g, content(), "nib")
    catch(g, content(), "gorp")
    assert g.pages == ["kobold"]
    assert catch(g, content(), "gorp") == "Gorp is not here to catch."
