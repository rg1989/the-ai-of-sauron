"""What a cast spell did, in words for the DM (game/rules/casting.py): each figure's outcome, who was caught, who
went down, who lost Concentration.

    fact(game, job, strikes, told) -> str
"""

from game.rules import defeat
from game.rules.events import Events
from game.state.model import Game


def names(items: list[str]) -> str:
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"


def fact(game: Game, job, strikes: list[dict], told: Events, mode: str = "catch", owns: dict | None = None) -> str:
    """What the spell did, in words for the DM: each figure's outcome, who was caught (slain, laid to rest) or went
    down. `mode`: the act's defeat mode (game/rules/defeat.py)."""
    me, name = job.me.name, job.entry["name"]
    slot = f" with a level {job.slot} slot" if job.slot and not job.free else ""
    parts = [_outcome(game, s, job) for s in strikes]
    whats = told.list
    ended = [e for e in whats if e[0] in defeat.GONE]
    down = [game.figures[e[1]].name for e in whats if e[0] == "down"]
    lost = [game.figures[e[1]].name for e in whats if e[0] == "concentration" and not e[2]["kept"]]
    fact = f"{me} cast {name}{slot}: {'; '.join(p for p in parts if p) or 'it took hold'}."
    for status, fid in ended:
        own = defeat.own_of(owns, fid, status)
        fact += " " + defeat.said(status, own)["fact"].format(name=game.figures[fid].name)
    if down:
        fact += f" {names(down)} is down, {defeat.words(mode)['down']} until the fight ends."
    if lost:
        fact += f" {names(lost)} lost Concentration."
    return fact


def _outcome(game: Game, strike: dict, job) -> str:
    them = game.figures[strike["target"]].name
    what = strike["what"]
    if what == "heal":
        return f"{them} regained {strike['healed']} hit points"
    if what == "buff":
        return f"{them} is under {job.entry['name']}"
    if what == "save":
        took = f"took {strike['damage']} damage" if strike["damage"] else "took no damage"
        held = "made the save" if strike["saved"] else "failed the save"
        return f"{them} {held} and {took}" if strike.get("dice") is not None else f"{them} {held}"
    if strike["hit"]:
        crit = " (a critical hit)" if strike["crit"] else ""
        return f"{them} was hit for {strike['damage']} damage{crit}"
    return f"it missed {them}" + (f" ({strike['damage']} damage all the same)" if strike["damage"] else "")
