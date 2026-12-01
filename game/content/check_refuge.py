"""The act's refuge is a place a beaten party can wake (game/table/refuge.py): `"refuge": {"zone", "place",
"line"}`; its zone is a built zone of the act that opens at the start, its place a named place of that zone (an
area, object, door, building or set: game/dm/board_text.py named_places), with free squares for four heroes within
four squares of it once the act's people stand where it places them; its line is a sentence for the DM.

    problems(content) -> list[str]
"""

from game.content.model import Content
from game.rules.grid import distance
from game.rules.walk import free_spots
from game.state.model import Game
from game.table.cast import figure_of_person
from game.table.refuge import NEAR, ROOM_FOR, place_cell


def problems(content: Content) -> list[str]:
    act = content.act
    refuge = act.refuge
    if refuge is None:
        return []
    where = f"act {act.id}: refuge"
    if not isinstance(refuge, dict):
        return [f"{where}: give {{zone, place, line}}"]
    out = [] if str(refuge.get("line", "")).strip() else [f"{where}: write its line, a line for the DM"]
    zone_id = refuge.get("zone")
    zone = content.zones.get(zone_id)
    if zone is None or zone_id not in {entry["zone"] for entry in act.zones}:
        return out + [f"{where}: zone {zone_id} is no built zone of the act"]
    if not any(entry["zone"] == zone_id and entry.get("opens") == "start" for entry in act.zones):
        out.append(f"{where}: zone {zone_id} does not open at the start")
    at = place_cell(zone, refuge.get("place", ""))
    if at is None:
        return out + [f"{where}: {zone_id} has no place {refuge.get('place')!r}"]
    if len(_room(content, zone, at)) < ROOM_FOR:
        out.append(f"{where}: {refuge['place']} has no free squares for {ROOM_FOR} heroes within {NEAR} squares")
    return out


def _room(content: Content, zone, at) -> list:
    figures = {p.id: figure_of_person(p) for p in content.act.people.values()}
    game = Game(id="check", world="", act=content.act.id, zone=zone.id, figures=figures)
    return [cell for cell in free_spots(game, zone, at) if distance(cell, at) <= NEAR]
