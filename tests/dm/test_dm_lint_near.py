"""The narration lint, part 6: 'at' and 'by' mean standing there only after a standing verb (finding 7)."""

from tests.dm.fixtures import has, make_game, narrate


def far_gorp():
    game = make_game()
    game.figures["gorp"].cell = (28, 3)
    return game


def test_throwing_or_sneering_at_a_far_place_is_fine():
    assert narrate("Gorp throws a pie at the old well.", far_gorp()) == []
    assert narrate("Gorp sneers at the old well.", far_gorp()) == []
    assert narrate("Gorp stares longingly at the old well.", far_gorp()) == []


def test_standing_or_waiting_at_a_far_place_is_refused():
    assert has(narrate("Gorp waits at the old well.", far_gorp()), "Gorp is not near the old well")
    assert has(narrate("Gorp stands quietly by the old well.", far_gorp()), "Gorp is not near the old well")


def test_a_figure_named_right_before_by_stands_there():
    assert has(narrate("Gorp, by the old well, hums.", far_gorp()), "Gorp is not near the old well")


def test_at_a_heros_side_is_still_near():
    game = make_game()
    game.figures["folio"].cell = (25, 25)
    assert has(narrate("Folio flutters at Roman's side.", game), "Folio is not near Roman")


def test_moving_to_a_far_place_with_no_walk_is_refused():
    # play-2 hand [173]: "Peep bounces to the well rope and pats it fondly" while Peep stood 11 squares away
    problems = narrate("Gorp bounces to the well rope and pats it fondly.", far_gorp())
    assert has(problems, "Gorp is not near the old well")
    assert has(narrate("Gorp scurries back to the old well.", far_gorp()), "Gorp is not near the old well")


def test_moving_to_a_place_the_figure_stands_at_passes():
    game = far_gorp()
    game.figures["gorp"].cell = (9, 24)
    assert narrate("Gorp bounces to the well rope and pats it fondly.", game) == []


def test_heading_toward_a_far_place_or_talking_to_someone_passes():
    assert narrate("Gorp scurries toward the old well.", far_gorp()) == []
    assert narrate("Gorp squeaks to Roman about the old well.", far_gorp()) == []


def test_heading_toward_the_place_the_figure_stands_in_is_refused():
    # play-3 slice [124]: "Gorp backs toward Well Lane" while he stood in Well Lane
    assert has(narrate("Gorp backs toward Well Lane, ready to bolt.", make_game()), "Gorp already stands at")


def test_heading_toward_a_far_place_passes():
    assert narrate("Gorp backs toward Well Lane, ready to bolt.", far_gorp()) == []


def test_looking_toward_the_place_one_stands_in_passes():
    assert not has(narrate("Gorp glances toward the old well.", make_game()), "already stands")


def test_turning_facing_gesturing_leaning_reaching_toward_here_pass():
    game = make_game()
    for verb in ("turns", "faces", "gestures", "leans", "reaches"):
        assert not has(narrate(f"Gorp {verb} toward the old well.", game), "already stands"), verb
