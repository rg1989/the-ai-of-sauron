"""The narration lint, part 5: who acts here (findings 2, 4, 8): new creatures, people named only in the act's
text, and people named as elsewhere."""

from tests.dm.fixtures import has, make_game, narrate

# A new creature of a kind already on the board (finding 2)


def test_another_kobold_doing_anything_needs_spawn():
    assert has(narrate("Another kobold squeaks from the bush."), "spawn it first")
    assert has(narrate("A third kobold giggles behind the stall."), "spawn it first")


def test_more_kobolds_than_stand_here_need_spawn():
    assert has(narrate("Two more kobolds tumble out of the barrel."), "spawn it first")
    assert has(narrate("Three kobolds giggle by the well."), "spawn it first")


def test_as_many_kobolds_as_stand_here_are_fine():
    assert narrate("Two kobolds giggle by the old well.") == []
    assert narrate("The other kobold squeaks.") == []


def test_a_kobold_said_to_hide_somewhere_is_a_new_one():
    assert has(narrate("A kobold hides in the bush."), "spawn it first")


def test_a_kobold_doing_something_plain_may_be_one_of_those_here():
    assert narrate("A kobold squeals as the staff lands.") == []


# Someone named only in the act's text, said to act here (finding 4)


def test_a_person_named_only_in_a_quest_may_not_act_here():
    assert has(narrate("Penny waves from the stall."), "'Penny' is not on the BOARD")
    assert has(narrate("Queen Buzzbelle buzzes over the maypole."), "'Queen Buzzbelle' is not on the BOARD")


def test_a_person_named_only_in_the_act_may_be_spoken_of():
    assert narrate("Penny's balloons bob over the square.") == []
    assert narrate("Nib mutters something about Penny.") == []


def test_a_place_may_stand():
    assert narrate("The Inkwell Tower stands tall over Well Lane.") == []


# Named as elsewhere, and inverted forms (finding 8)


def test_someone_named_as_elsewhere_is_fine():
    assert narrate("Far below, Snikk sits counting coppers.") == []
    assert narrate("Down in the Underburrow, Snikk counts coppers and waits.") == []


def test_a_motion_after_a_comma_belongs_to_the_subject():
    assert narrate("Nib squeals for Maple, running in circles.") == []


def test_an_inverted_arrival_of_someone_elsewhere_is_not_here():
    problems = narrate("In walks Maple.")
    assert has(problems, "Maple Crumbsworth is not here")
    assert not has(problems, "'In'")


def test_an_inverted_arrival_of_someone_here_is_fine():
    game = make_game()
    assert narrate("In walks Folio, pages flapping.", game) == []


def test_absent_person_contraction_arriving_is_refused():
    assert has(narrate("Maple's arriving at the gate."), "Maple Crumbsworth is not here")
