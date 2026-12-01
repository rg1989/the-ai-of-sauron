"""`model <world> <id...> --yes "<words>" --cap <credits | $dollars> [--again] [--job <name>]`: Tripo's chain for
each figure (chain.py). It says what the rest costs before it spends, and stops before a call over the cap.

    run_model(deps, world, ids, yes, cap, again, job) -> exit code (1 when a figure stopped)
"""

from tools.figures import casting
from tools.figures.chain import Run, make
from tools.figures.deps import Deps
from tools.figures.money import Cap, Purse, Refused, consent
from tools.figures.prices import STEP_KEYS, chain_credits, credits_text
from tools.figures.state import load, step_status
from tools.figures.stop import Stop
from tools.figures.tripo import Tripo


def run_model(deps: Deps, world: str, ids: list[str], yes: str | None, cap: str | None, again: bool, job: str) -> int:
    consent(yes, cap)
    limit = Cap.parse(cap)
    figures = casting.pick(casting.load(deps.roots, world), ids)
    key = deps.env.get("TRIPO_API_KEY", "")
    if not key:
        raise Refused("TRIPO_API_KEY is not set. Nothing was sent.")
    _say_plan(deps, world, figures, limit)
    tripo = Tripo(deps.web, key, deps.sleep)
    run = Run(deps, world, tripo, Purse(limit.credits(), "credits"), f"{job} ({limit.text})", yes, again)
    code = 0
    for figure in figures:
        try:
            make(run, figure)
        except Stop as stop:
            deps.say(str(stop))
            code = 1
    deps.say(f"This run spent {run.purse.spent:g} credits (cap {limit.text}).")
    return code


def _say_plan(deps: Deps, world: str, figures, limit: Cap) -> None:
    total = 0
    for figure in figures:
        state = load(deps.roots.state(world, figure.id))
        paid = {key for key in STEP_KEYS if step_status(state, key) in ("done", "sent")}
        left = chain_credits(figure, paid)
        total += left
        steps = [key for key in STEP_KEYS if key not in paid]
        deps.say(f"  {figure.id}: {', '.join(steps) or 'nothing'} to send, {credits_text(left)} at most")
    deps.say(f"This run: {credits_text(total)} at most; the cap is {limit.text}.")
