from game.rules import path
from tests.rules.boards import zone

OPEN = [
    ".....",
    ".....",
    ".....",
]


def legal(z, steps):
    """Each step goes one square (8 ways), onto a walkable square, never cutting a blocked corner."""
    for (x0, y0), (x1, y1) in zip(steps, steps[1:], strict=False):
        assert max(abs(x1 - x0), abs(y1 - y0)) == 1
        assert z.walkable((x1, y1))
        if x1 != x0 and y1 != y0:
            assert z.walkable((x1, y0)) and z.walkable((x0, y1))


def test_every_step_costs_one_even_a_diagonal():
    cost, _ = path.search(zone(OPEN), (0, 0), 10)
    assert cost[(4, 0)] == 4
    assert cost[(2, 2)] == 2
    assert cost[(0, 0)] == 0


def test_rough_ground_costs_two():
    cost, _ = path.search(zone([".~."]), (0, 0), 10)
    assert cost[(1, 0)] == 2
    assert cost[(2, 0)] == 3


def test_a_diagonal_never_cuts_a_blocked_corner():
    z = zone([".#", ".."])
    cost, came = path.search(z, (0, 0), 10)
    assert cost[(1, 1)] == 2  # round the corner, not across it
    legal(z, path.route(came, (0, 0), (1, 1)))


def test_walls_block_and_the_route_goes_round():
    z = zone(
        [
            ".....",
            ".###.",
            ".....",
        ]
    )
    cost, came = path.search(z, (2, 0), 10)
    assert cost[(2, 2)] == 6  # round the end of the wall, never across its corners
    steps = path.route(came, (2, 0), (2, 2))
    assert steps[0] == (2, 0) and steps[-1] == (2, 2)
    legal(z, steps)


def test_foes_squares_cannot_be_entered():
    z = zone(["#####", ".....", "#####"])
    cost, _ = path.search(z, (0, 1), 10, foes=frozenset({(2, 1)}))
    assert (2, 1) not in cost
    assert (4, 1) not in cost


def test_closed_squares_cannot_be_entered():
    cost, _ = path.search(zone(["....."]), (0, 0), 10, closed=frozenset({(2, 0)}))
    assert (3, 0) not in cost


def test_the_budget_limits_the_search():
    cost, _ = path.search(zone(["......"]), (0, 0), 3)
    assert max(cost.values()) == 3
    assert (4, 0) not in cost


def test_a_route_runs_straight_where_it_can():
    _, came = path.search(zone(OPEN), (0, 1), 10)
    assert path.route(came, (0, 1), (4, 1)) == [(0, 1), (1, 1), (2, 1), (3, 1), (4, 1)]


def test_route_to_the_start_and_to_nowhere():
    _, came = path.search(zone([".#."]), (0, 0), 10)
    assert path.route(came, (0, 0), (0, 0)) == [(0, 0)]
    assert path.route(came, (0, 0), (2, 0)) is None


def test_a_figure_standing_on_a_blocked_square_can_walk_out():
    z = zone(["..."], blocked=["A1"])
    cost, _ = path.search(z, (0, 0), 5)
    assert cost[(1, 0)] == 1
