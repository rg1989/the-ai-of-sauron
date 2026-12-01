"""The mock's board commands: walk, attack, End turn, travel. Each returns (status, body) as the real routes do:
{"ok": true, "v": N}, or {"error": "<reason>"} with 400, 403 or 409."""

import random
import re

from tools.mock import fight
from tools.mock.zone import cell_of, find_path, free_beside, walkable

STAFF = (1, 6, 3)  # 1d6+3
TO_HIT = 9  # the mock's heroes hit nearly always, so a look at hits and drops needs few tries
NOTICE_SQUARES = 6


def ok(t) -> tuple[int, dict]:
    return 200, {"ok": True, "v": t.v}


def refuse(status: int, reason: str) -> tuple[int, dict]:
    return status, {"error": reason}


def my_hero(t, client: str, seat_id) -> tuple[dict | None, tuple | None]:
    if t.phase != "play":
        return None, refuse(409, "The game has not begun.")
    seat = t.seat_by_id(seat_id)
    if not seat:
        return None, refuse(400, "There is no such seat.")
    if t.played_by(seat) != client:
        return None, refuse(403, "That is not your seat.")
    return t.figures[seat["hero"]], None


def turn_refusal(t, hero: dict) -> tuple | None:
    if not t.fight:
        return None
    now = fight.current(t)
    if now != hero["id"]:
        return refuse(409, f"It is {t.figures[now]['name']}'s turn.")
    return None


def floor_refusal(t) -> tuple | None:
    return None if t.floor["open"] else refuse(409, t.floor["why"])


def first_refusal(*checks):
    return next((c for c in checks if c), None)


# ---- walk
def walk(t, client: str, body: dict) -> tuple[int, dict]:
    hero, bad = my_hero(t, client, body.get("seat"))
    if bad:
        return bad
    cell = body.get("cell")
    bad = first_refusal(floor_refusal(t), turn_refusal(t, hero), _cell_refusal(t, hero, cell))
    if bad:
        return bad
    path = find_path(t.zones[t.zone], hero["cell"], cell, fight.taken_cells(t, hero["id"]))
    if not path:
        return refuse(409, "There is no way there.")
    if t.fight and len(path) - 1 > t.fight["move_left"]:
        return refuse(409, f"Too far: {t.fight['move_left']} squares left.")
    hero["cell"] = list(cell)
    open_doors(t, path)
    if t.fight:
        fight.spend(t, squares=len(path) - 1)
    t.emit("cue", cue="walk", who=hero["id"], path=path)
    if t.fight:
        fight.end_if_spent(t)
    else:
        _maybe_noticed(t, hero)
    return ok(t)


def open_doors(t, path: list) -> None:
    doors = {cell_of(name): name for name in t.zones[t.zone].get("doors", {})}
    for step in path:
        if tuple(step) in doors:
            t.doors_open.add(doors[tuple(step)])


def _cell_refusal(t, hero: dict, cell) -> tuple | None:
    if not (isinstance(cell, list) and len(cell) == 2):
        return refuse(400, "Pick a square.")
    if not walkable(t.zones[t.zone], tuple(cell)):
        return refuse(409, "Nobody can stand there.")
    if tuple(cell) in fight.taken_cells(t, hero["id"]):
        return refuse(409, "Someone stands there already.")
    return None


def _maybe_noticed(t, hero: dict) -> None:
    foes = [f for f in t.figures.values() if f["side"] == "foe" and fight.here(t, f["id"])]
    near = [f for f in foes if fight.distance(f["cell"], hero["cell"]) <= NOTICE_SQUARES]
    if not near:
        return
    t.say_line("nib", "Intruders! Pie-snatchers! Gorp, defend the crust!", "squeaky, outraged")
    fight.start(t, [f["id"] for f in foes])


# ---- attack
def attack(t, client: str, body: dict) -> tuple[int, dict]:
    hero, bad = my_hero(t, client, body.get("seat"))
    if bad:
        return bad
    target = fight.here(t, body.get("target", ""))
    bad = first_refusal(_attack_refusal(t, hero, target), floor_refusal(t), turn_refusal(t, hero))
    if bad:
        return bad
    fight.spend(t, action=True)
    strike(t, hero, target)
    if not fight.end_if_over(t):
        fight.end_if_spent(t)
    return ok(t)


def _attack_refusal(t, hero: dict, target: dict | None) -> tuple | None:
    if not t.fight:
        return refuse(409, "There is no fight. Say what you do instead.")
    if not target or target["side"] != "foe":
        return refuse(400, "That is not a foe.")
    if t.fight["action_used"]:
        return refuse(409, "Your action is used. Move, or end your turn.")
    if fight.distance(hero["cell"], target["cell"]) > 1:
        return refuse(409, f"{target['name']} is out of reach. Walk closer first.")
    return None


def strike(t, hero: dict, target: dict) -> None:
    d20 = random.randint(1, 20)
    total = d20 + TO_HIT
    hit = total >= target["ac"]
    damage = random.randint(STAFF[0], STAFF[1]) + STAFF[2] if hit else None
    t.emit("cue", changed=False, cue="attack", who=hero["id"], target=target["id"], use="staff")
    t.emit(
        "roll",
        changed=False,
        who=hero["id"],
        what="attack",
        label=f"{hero['name']} attacks {target['name']}",
        dice=[d20],
        bonus=TO_HIT,
        total=total,
        against=f"AC {target['ac']}",
        ok=hit,
        crit=d20 == 20,
        damage=damage,
    )
    if not hit:
        t.emit("cue", changed=False, cue="miss", who=target["id"], by=hero["id"])
        return
    target["hp"] = max(0, target["hp"] - damage)
    t.emit("cue", cue="hit", who=target["id"], by=hero["id"], use="staff")
    drop_one(t, target)
    if target["hp"] == 0:
        catch(t, target)


def _new_ground(t, held: dict, cell) -> dict:
    t.ground_made += 1
    item = {
        "id": f"g{t.ground_made}",
        "item": held["item"],
        "skin": held.get("skin"),
        "zone": t.zone,
        "cell": list(cell),
    }
    t.ground.append(item)
    return item


def drop_one(t, figure: dict) -> None:
    hand = "right" if "right" in figure["holds"] else "left" if "left" in figure["holds"] else None
    if not hand:
        return
    item = _new_ground(t, figure["holds"].pop(hand), figure["cell"])
    t.emit("cue", cue="drop", who=figure["id"], item=item["id"])


def catch(t, figure: dict) -> None:
    while figure["holds"]:
        drop_one(t, figure)
    figure["status"] = "caught"
    t.emit("cue", cue="burst", who=figure["id"])
    t.say_line("narrator", f"{figure['name']} bursts into a flurry of paper pages that flutter home to Folio.")


# ---- end turn
PASS_WORDS = re.compile(r"\b(pass|end (my )?turn|skip (my )?turn|i'?m done|that'?s all|done)\b", re.I)


def end_turn(t, client: str, body: dict) -> tuple[int, dict]:
    hero, bad = my_hero(t, client, body.get("seat"))
    if bad:
        return bad
    if not t.fight:
        return refuse(409, "There is no fight: nobody has turns.")
    bad = turn_refusal(t, hero)
    if bad:
        return bad
    fight.advance(t)
    return ok(t)


# ---- travel
def travel(t, client: str, body: dict, after) -> tuple[int, dict]:
    hero, bad = my_hero(t, client, body.get("seat"))
    if bad:
        return bad
    exit_ = next((e for e in t.exits() if e["cell"] == body.get("exit")), None)
    bad = first_refusal(_travel_refusal(t, exit_), floor_refusal(t))
    if bad:
        return bad
    move_party(t, exit_["zone"])
    after(exit_["zone"])
    return ok(t)


def _travel_refusal(t, exit_: dict | None) -> tuple | None:
    if t.fight:
        return refuse(409, "Not while a fight is on.")
    if not exit_:
        return refuse(400, "That is not a way out.")
    if not exit_["open"]:
        return refuse(409, exit_["why"])
    return None


ARRIVE = {"underburrow": [4, 10], "thimblewick": [11, 23]}


def move_party(t, zone_id: str) -> None:
    going = [f for f in t.figures.values() if fight.here(t, f["id"]) and (f["side"] == "hero" or f["follows"])]
    for figure in going:
        t.emit("cue", changed=False, cue="travel", who=figure["id"], to=zone_id)
    zone = t.zones[zone_id]
    taken = {tuple(f["cell"]) for f in t.figures.values() if f["zone"] == zone_id}
    cells = free_beside(zone, ARRIVE[zone_id], taken, len(going))
    for figure, cell in zip(going, cells, strict=False):
        figure.update({"zone": zone_id, "cell": cell})
    t.zone = zone_id
    t.doors_open = set()
    t.state_beat()
