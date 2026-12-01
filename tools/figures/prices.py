"""What each paid step costs (docs/spend.md, "gothic pilot": Tripo's price page and the pilot's real numbers).

STEP_KEYS: the Tripo steps of a figure in order (the keys of its state file)
step_credits(key, figure) -> what that step costs for this figure (a prop's one step: PROP)
chain_credits(figure, done) -> the credits of the steps not in `done`
"""

from tools.figures.casting import Figure

MODEL = 40  # image-to-model with the detailed texture
RIG = 25
CLIP = 10  # a clip
PROP = 30  # text-to-model with the detailed texture (the pie and the weapons: docs/spend.md)
CREDIT_USD = 0.01
PICTURE_USD = 0.06  # one 2K Gemini picture: the API gives no price; the old project's measured price


def step_credits(key: str, figure: Figure) -> int:
    return {"model": MODEL, "rig-check": 0, "rig": RIG, "clips": CLIP * len(figure.clips)}[key]


STEP_KEYS = ("model", "rig-check", "rig", "clips")


def chain_credits(figure: Figure, done: set[str]) -> int:
    return sum(step_credits(key, figure) for key in STEP_KEYS if key not in done)


def credits_text(credits: float) -> str:
    return f"{credits:.0f} credits, ${credits * CREDIT_USD:.2f}"


def dollars(amount: float) -> str:
    return f"${amount:.2f}"
