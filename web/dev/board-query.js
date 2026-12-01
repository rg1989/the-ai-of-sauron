// The board dev page's address (web/dev/board.html): which zone of which world it shows, and where its camera opens.
//
//   boardPlace(search) -> {zone, world}       ?zone=<id>&world=<world>; the default is the first campaign's village
//   startCell(search, zoneId, zone) -> [x, y]  ?at=<square>, else the page's own start of that zone (the Inkwell
//                                              Tower door, the ladder), else the zone's first hero spawn, else A1

/* global URLSearchParams */
import { cellXY } from "../js/board/diorama/tiles.js";

const START = { thimblewick: "I15", underburrow: "D10" };

export function boardPlace(search) {
  const query = new URLSearchParams(search || "");
  return { zone: query.get("zone") || "thimblewick", world: query.get("world") || "dappled-downs" };
}

function firstSpawn(zone) {
  const spawns = zone && zone.spawns;
  const list = Array.isArray(spawns) ? spawns : spawns && spawns.hero;
  return Array.isArray(list) && Array.isArray(list[0]) ? list[0] : null;
}

export function startCell(search, zoneId, zone) {
  const at = new URLSearchParams(search || "").get("at");
  return (at && cellXY(at)) || (START[zoneId] && cellXY(START[zoneId])) || firstSpawn(zone) || [0, 0];
}
