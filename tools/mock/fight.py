"""The mock's fight: an order, a turn budget (one action, the movement), End turn, and the kobolds' turns by code
(walk toward the nearest hero, then a swipe). The dice are random; the beats are the real ones (roll, cues)."""

import random

from tools.mock.zone import find_path

TO_HIT = 5
CLAWS = (1, 4, 2)  # 1d4+2


def here(t, fid: str) -> dict | None:
    figure = t.figures.get(fid)
    return figure if figure and figure["zone"] == t.zone and figure["status"] == "here" else None


def current(t) -> str | None:
    return t.fight["order"][t.fight["at"]] if t.fight else None


def start(t, foes: list[str]) -> None:
    heroes = [s["hero"] for s in t.seats]
    order = []
    for index, hero_id in enumerate(heroes):
        order.append(hero_id)
        if index < len(foes):
            order.append(foes[index])
    order += foes[len(heroes) :]
    t.fight = {"round": 1, "order": order, "at": 0, "action_used": False, "move_left": 0, "speed": 0}
    _fresh_budget(t)
    t.emit("cue", cue="turn", who=current(t))


def _fresh_budget(t) -> None:
    speed = t.figures[current(t)]["speed"]
    t.fight.update({"action_used": False, "move_left": speed, "speed": speed})


def foes_left(t) -> list[str]:
    return [fid for fid in t.fight["order"] if here(t, fid) and t.figures[fid]["side"] == "foe"]


def end_if_over(t) -> bool:
    if foes_left(t):
        return False
    t.fight = None
    t.state_beat()
    t.say_line("narrator", "The lane goes quiet. Crumbs drift down like snow. The fight is over.")
    return True


def advance(t) -> None:
    """The next one in the order takes its turn; the kobolds' turns run at once, by code."""
    for _ in range(len(t.fight["order"]) * 2):
        t.fight["at"] += 1
        if t.fight["at"] >= len(t.fight["order"]):
            t.fight["at"] = 0
            t.fight["round"] += 1
        if not here(t, current(t)):
            continue
        _fresh_budget(t)
        t.emit("cue", cue="turn", who=current(t))
        if t.figures[current(t)]["side"] != "foe":
            return
        foe_turn(t, current(t))
        if end_if_over(t):
            return


def spend(t, action: bool = False, squares: int = 0) -> None:
    """Use the action and/or squares (the change goes out with the next beat); a turn with nothing left ends."""
    if action:
        t.fight["action_used"] = True
    t.fight["move_left"] = max(0, t.fight["move_left"] - squares)


def end_if_spent(t) -> None:
    if t.fight and t.fight["action_used"] and t.fight["move_left"] == 0:
        advance(t)


def distance(a, b) -> int:
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def taken_cells(t, but: str) -> set:
    return {
        tuple(f["cell"]) for f in t.figures.values() if f["zone"] == t.zone and f["status"] == "here" and f["id"] != but
    }


def _nearest_hero(t, foe: dict) -> dict | None:
    heroes = [f for f in t.figures.values() if f["side"] == "hero" and here(t, f["id"]) and not f.get("down")]
    return min(heroes, key=lambda h: distance(h["cell"], foe["cell"]), default=None)


def _close_in(t, foe: dict, target: dict) -> None:
    taken = taken_cells(t, foe["id"]) - {tuple(target["cell"])}
    path = find_path(t.zones[t.zone], foe["cell"], target["cell"], taken)
    if not path or len(path) < 3:
        return
    steps = path[: min(len(path) - 1, foe["speed"] + 1)]
    foe["cell"] = steps[-1]
    t.emit("cue", cue="walk", who=foe["id"], path=steps)


def foe_turn(t, fid: str) -> None:
    foe = t.figures[fid]
    target = _nearest_hero(t, foe)
    if not target:
        return
    if distance(foe["cell"], target["cell"]) > 1:
        _close_in(t, foe, target)
    if distance(foe["cell"], target["cell"]) <= 1:
        swipe(t, foe, target)
    else:
        t.say_line(fid, "You'll never catch me! Never ever!", "squeaky, smug")


def swipe(t, foe: dict, target: dict) -> None:
    d20 = random.randint(1, 20)
    total = d20 + TO_HIT
    hit = total >= target["ac"]
    damage = random.randint(CLAWS[0], CLAWS[1]) + CLAWS[2] if hit else None
    t.emit("cue", changed=False, cue="attack", who=foe["id"], target=target["id"], use="claws")
    t.emit(
        "roll",
        changed=False,
        who=foe["id"],
        what="attack",
        label=f"{foe['name']} swipes at {target['name']}",
        dice=[d20],
        bonus=TO_HIT,
        total=total,
        against=f"AC {target['ac']}",
        ok=hit,
        crit=d20 == 20,
        damage=damage,
    )
    if hit:
        target["hp"] = max(0, target["hp"] - damage)
        target["down"] = target["hp"] == 0
        t.emit("cue", cue="hit", who=target["id"], by=foe["id"], use="claws")
    else:
        t.emit("cue", changed=False, cue="miss", who=target["id"], by=foe["id"])
