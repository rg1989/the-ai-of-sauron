"""Things in hands and on the ground: drop, pick up, give.

A held item is a Held (item id and skin); what lies on the ground is a GroundItem with an id "g1", "g2", ... that
is never reused (Game.ground_made counts them). Each function changes the state and returns what happened, or a
reason a player can read.
"""

from game.rules import disarm
from game.rules.grid import distance
from game.state.model import Figure, Game, GroundItem, Held

HANDS = ("right", "left")


def new_ground_id(game: Game) -> str:
    game.ground_made += 1
    return f"g{game.ground_made}"


def drop(game: Game, figure_id: str, hand: str):
    """The figure lets go of what its `hand` holds: it lies on the figure's square. Returns the GroundItem."""
    fig = game.figures[figure_id]
    held = fig.holds.get(hand)
    if held is None:
        return f"{fig.name} holds nothing in the {hand} hand."
    del fig.holds[hand]
    disarm.bare_handed(fig, held.item)  # a creature's weapon attack goes with its weapon
    lying = GroundItem(id=new_ground_id(game), item=held.item, zone=fig.zone, cell=fig.cell, skin=held.skin)
    game.ground.append(lying)
    return lying


def free_hand(fig: Figure) -> str | None:
    return next((hand for hand in HANDS if hand not in fig.holds), None)


def pick_up(game: Game, figure_id: str, ground_id: str):
    """The figure picks up a ground item within 1 square into a free hand (right first).
    Returns (hand, Held)."""
    fig = game.figures[figure_id]
    lying = next((g for g in game.ground if g.id == ground_id and g.zone == fig.zone), None)
    if lying is None:
        return "There is no such thing on the ground here."
    if distance(lying.cell, fig.cell) > 1:
        return f"The {lying.item} is too far away to pick up."
    hand = free_hand(fig)
    if hand is None:
        return f"{fig.name}'s hands are full."
    game.ground.remove(lying)
    fig.holds[hand] = Held(lying.item, lying.skin)
    return hand, fig.holds[hand]


def give(game: Game, from_id: str, to_id: str, hand: str):
    """`from_id` hands what its `hand` holds to `to_id`, who stands within 1 square and has a free hand.
    Returns (the taker's hand, Held)."""
    giver, taker = game.figures[from_id], game.figures[to_id]
    held = giver.holds.get(hand)
    if held is None:
        return f"{giver.name} holds nothing in the {hand} hand."
    if giver.id == taker.id:
        return f"{giver.name} cannot give something to themself."
    if taker.zone != giver.zone or taker.status != "here" or distance(taker.cell, giver.cell) > 1:
        return f"{taker.name} is too far away to take it."
    into = free_hand(taker)
    if into is None:
        return f"{taker.name}'s hands are full."
    del giver.holds[hand]
    disarm.bare_handed(giver, held.item)  # a creature's weapon attack goes with its weapon
    taker.holds[into] = held
    return into, held
