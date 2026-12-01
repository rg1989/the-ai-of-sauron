"""choose(answer, rng, floor=0.05) -> option id: a roll on a choice answer's probabilities.

Options under the floor are dropped, the rest renormalised, and `rng.random()` picks one: the pick is varied, not
always the model's top option. When every option is under the floor, the model's own choice; a broken answer, None.
"""

FLOOR = 0.05


def choose(answer, rng, floor: float = FLOOR):
    odds = _odds(answer)
    if odds is None:
        return None
    kept = [(option, p) for option, p in odds if p >= floor]
    if not kept:
        choice = answer.get("choice")
        return choice if isinstance(choice, str) else None
    total = sum(p for _, p in kept)
    roll = rng.random() * total
    for option, p in kept:
        roll -= p
        if roll < 0:
            return option
    return kept[-1][0]


def _odds(answer):
    """[(option, probability)] in the answer's order, or None."""
    if not isinstance(answer, dict) or not isinstance(answer.get("probabilities"), dict):
        return None
    odds = []
    for option, p in answer["probabilities"].items():
        try:
            odds.append((str(option), float(p)))
        except (TypeError, ValueError):
            return None
    return odds or None
