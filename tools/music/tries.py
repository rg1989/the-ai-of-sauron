"""Each track's tries, music/<world>.tries.json: {"<id>": {"tries": n, "yes": "<the owner's words>", "failed"?}}.

load(roots, world) -> dict      save(roots, world, tries)
"""

from tools.figures import state


def load(roots, world: str) -> dict:
    return state.load(roots.tries(world))


def save(roots, world: str, tries: dict) -> None:
    state.save(roots.tries(world), tries)
