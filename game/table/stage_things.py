"""The stagehand's things: drop, pick up, give and spawn (docs/integration.md section 5).

- drop: what a hand holds (by hand or by item id), or a thing from a hero's pack, onto the figure's square.
  After each of these a hero's numbers follow what it holds now (game/rules/sheets.py refresh), before the cue.
- pick_up: a ground item within 1 square into a free hand; a hero with full hands puts it in the pack. In a fight
  a hero's pick-up uses the turn's free object interaction (Fight.handled), else the action.
- give: the giver holds the item, has it in the pack, or has it in stock (what a person can hand out: Maple's
  pies, as many as wanted; a counted stock only while one is left: game/rules/stock.py); or "ground" with a ground
  item id near the taker. The taker stands within GIVE_REACH squares; it goes to a free hand, else into a hero's
  pack. A thing `stolen` (game/table/stage_steal.py) comes out of the giver's pack
  first and goes into the taker's pack.
- spawn: a newcomer of a spawnable kind with a new name, on the free square nearest the figure it stands beside;
  at most ALIVE newcomers stand at once. A foe spawned in a fight joins it. It walks in from the nearest door, way
  out or edge of the zone (game/rules/walk_in.py): the spawn cue carries that path.
"""

import re

from game.rules import disarm, fight, gear, items, stock, weapons
from game.rules.board import open_on_the_way
from game.rules.grid import distance
from game.rules.sheets import refresh
from game.rules.walk import free_spots
from game.rules.walk_in import walk_in
from game.state.model import GroundItem, Held
from game.table.cast import figure_of_kind
from game.table.refusal import Refused, refuse_if

GIVE_REACH = 2
ALIVE = 3
SPAWN_SIDES = ("friend", "foe", "neutral")


def _hand_with(fig, item: str) -> str | None:
    return next((hand for hand in items.HANDS if hand in fig.holds and fig.holds[hand].item == item), None)


def _from_pack(fig, item: str) -> Held | None:
    held = next((h for h in fig.pack if h.item == item), None)
    if held is not None:
        fig.pack.remove(held)
    return held


def drop(stage, who: str, what: str) -> None:
    """`what` is a hand ("right", "left") or an item id the figure holds or carries."""
    fig = stage.figure(who)
    hand = what if what in items.HANDS else _hand_with(fig, what)
    if hand is not None:
        lying = items.drop(stage.game, who, hand)
        refuse_if(lying)
    else:
        held = _from_pack(fig, what)
        if held is None:
            raise Refused(f"{fig.name} has no {what} to drop.")
        lying = _lay(stage, fig, held)
    refresh(stage.game, stage.content, fig)
    stage.cue("drop", who=who, item=lying.id)


def _lay(stage, fig, held: Held):
    lying = GroundItem(id=items.new_ground_id(stage.game), item=held.item, zone=fig.zone, cell=fig.cell, skin=held.skin)
    stage.game.ground.append(lying)
    return lying


def pick_up(stage, who: str, ground_id: str) -> None:
    """In a fight a hero's pick-up is its turn's free object interaction, else the action (game/rules/gear.py)."""
    fig = stage.figure(who)
    if fig.side == "hero":
        _ground_near(stage, fig, ground_id, 1)
        refuse_if(gear.interaction(stage.game, fig))
    if items.free_hand(fig) is None and fig.side == "hero":
        lying = _ground_near(stage, fig, ground_id, 1)
        stage.game.ground.remove(lying)
        fig.pack.append(Held(lying.item, lying.skin))
    else:
        refuse_if(items.pick_up(stage.game, who, ground_id))
    refresh(stage.game, stage.content, fig)
    stage.cue("pick_up", who=who, item=ground_id)


def _ground_near(stage, fig, ground_id: str, reach: int):
    lying = next((g for g in stage.game.ground if g.id == ground_id and g.zone == fig.zone), None)
    if lying is None:
        raise Refused(f"There is no {ground_id} on the ground here: use a ground item id from the BOARD.")
    if distance(lying.cell, fig.cell) > reach:
        raise Refused(f"The {lying.item} is too far from {fig.name} to take.")
    return lying


def give(stage, item: str, frm: str, to: str, stolen: bool = False) -> None:
    taker = stage.figure(to)
    if frm == "ground":
        lying = _ground_near(stage, taker, item, GIVE_REACH)
        _check_room(taker)
        stage.game.ground.remove(lying)
        _receive(taker, Held(lying.item, lying.skin))
        refresh(stage.game, stage.content, taker)
        stage.cue("pick_up", who=to, item=item)
        return
    giver = stage.figure(frm)
    if giver.id == taker.id:
        raise Refused(f"{giver.name} cannot give something to themself.")
    if distance(giver.cell, taker.cell) > GIVE_REACH:
        raise Refused(f"{taker.name} is too far from {giver.name} to take it: walk them together first.")
    _check_room(taker)
    held = _let_go(stage, giver, item, stolen)
    if stolen:
        taker.pack.append(held)
    else:
        _receive(taker, held)
    refresh(stage.game, stage.content, giver)
    refresh(stage.game, stage.content, taker)
    stage.cue("give", who=frm, to=to, item=item)


def _check_room(taker) -> None:
    if items.free_hand(taker) is None and taker.side != "hero":
        raise Refused(f"{taker.name}'s hands are full.")


def _armed(content, item: str) -> bool:
    stats = (content.items.get(item) or {}).get("stats") or {}
    return weapons.is_weapon(content, item) or stats.get("cat") == "shield"


def _from_hand(stage, giver, item: str, unarmed_only: bool = False) -> Held | None:
    if unarmed_only and _armed(stage.content, item):
        return None
    hand = _hand_with(giver, item)
    if hand is None:
        return None
    held = giver.holds.pop(hand)
    disarm.bare_handed(giver, held.item)
    return held


def _from_stock(stage, giver, item: str, available_only: bool = False) -> Held | None:
    person = stage.content.act.people.get(giver.id)
    if person is None or item not in person.stock or item not in stage.content.items:
        return None
    if available_only and stock.left(stage.game, person, item) == 0:
        return None
    refuse_if(stock.hand_out(stage.game, person, item))  # a counted stock: only while one is left
    return Held(item)


def _let_go(stage, giver, item: str, stolen: bool = False) -> Held:
    """The thing the giver hands over: from a hand, the pack, or the stock (a new one of a catalogue item); when
    `stolen`, in the order stage_steal.takeable lists: pack, stock, then an unarmed hand (never a weapon or shield)."""
    if stolen:
        held = (
            _from_pack(giver, item)
            or _from_stock(stage, giver, item, available_only=True)
            or _from_hand(stage, giver, item, unarmed_only=True)
        )
    else:
        held = _from_hand(stage, giver, item) or _from_pack(giver, item) or _from_stock(stage, giver, item)
    if held is not None:
        return held
    raise Refused(f"{giver.name} has no {item} to give.")


def _receive(taker, held: Held) -> None:
    hand = items.free_hand(taker)
    if hand is not None:
        taker.holds[hand] = held
    else:
        taker.pack.append(held)


def spawn(stage, kind: str, name: str, near: str, side: str, holds: str | None = None) -> str:
    """Bring a newcomer onto the board. Returns its figure id (its name in lower case, made unique)."""
    content, game = stage.content, stage.game
    _spawnable(content, kind)
    name = " ".join(str(name).split())
    _new_name(stage, name)
    beside = stage.figure(near)
    if side not in SPAWN_SIDES:
        raise Refused(f"A newcomer's side is one of {', '.join(SPAWN_SIDES)}.")
    if holds and holds not in content.items:
        raise Refused(f"'{holds}' is not an item of the catalogue.")
    if len(_newcomers(stage)) >= ALIVE:
        raise Refused(f"{ALIVE} newcomers stand on the board already: use who is here.")
    spots = free_spots(game, content.zones[game.zone], beside.cell)
    if not spots:
        raise Refused(f"There is no room beside {beside.name}.")
    fid = _new_id(game, name)
    fig = figure_of_kind(content, kind, fid, name, game.zone, spots[0], side)
    if holds:
        fig.holds["right"] = Held(holds)
    game.figures[fid] = fig
    if game.fight is not None and side == "foe":
        fight.join(game, fid, stage.rng, stage.content)
    path = walk_in(game, content.zones[game.zone], spots[0])
    if path:
        open_on_the_way(game, content.zones[game.zone], path)
        stage.cue("spawn", who=fid, path=[list(c) for c in path])
    else:
        stage.cue("spawn", who=fid)
    return fid


def _spawnable(content, kind: str) -> None:
    if not content.kinds.get(kind, {}).get("spawnable"):
        kinds = sorted(k for k, v in content.kinds.items() if v.get("spawnable"))
        raise Refused(f"'{kind}' is not a kind you may spawn: use {', '.join(kinds) or 'none'}.")


def _new_name(stage, name: str) -> None:
    if not name:
        raise Refused("A newcomer needs a name.")
    taken = {p.name.lower() for p in stage.content.act.people.values()}
    taken |= {f.name.lower() for f in stage.game.figures.values()}
    taken |= {str(h.get("name", "")).lower() for h in stage.content.heroes.values()}
    if name.lower() in taken:
        raise Refused(f"The name {name} is taken: give the newcomer a new name.")


def _newcomers(stage) -> list[str]:
    people = stage.content.act.people
    return [f.id for f in stage.game.figures.values() if f.side != "hero" and f.id not in people and f.status == "here"]


def _new_id(game, name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "newcomer"
    fid, n = base, 2
    while fid in game.figures:
        fid, n = f"{base}-{n}", n + 1
    return fid
