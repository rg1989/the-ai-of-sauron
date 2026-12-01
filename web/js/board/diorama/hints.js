// What the thing under the pointer is and what a click on it does, in plain words. Pure: no three.js, no DOM.
//
// A door says it opens ("Open the Inkwell Tower's door"); a way out says where it goes ("Go down the old well to the
// Underburrow"); a named thing the players can use says they can look at it ("Look at the Missing Pages board"). A
// secret thing is never named: it is found by playing, not by pointing. Anything else has no hint.
//
//   hintOf(zone, hit, doorOf) -> {kind: "door" | "exit" | "object", name, hint, cell} | null
//     hit: pick.js objectAt's {kind, cell, squares?} or null; doorOf(cell) -> {open, locked, hidden} | null, the
//     board's state of the door on that square
//   wayOut(to) -> the hint of a way out named `to` ("The Underburrow (down the old well)")

import { cellName } from "./scatter.js";

const GOING = /^(up|down|through|over|across|into|out|along|round|under)\b/i;

// "The Underburrow" inside a sentence: "the Underburrow".
const inner = (name) => name.replace(/^(The|A|An) /, (word) => word.toLowerCase());
const upper = (text) => text.charAt(0).toUpperCase() + text.slice(1);

export function wayOut(to) {
  const parts = /^(.*?) \((.*)\)$/.exec(to);
  if (!parts) return `Follow ${inner(to)}`;
  const [, where, how] = parts;
  if (GOING.test(how)) return `Go ${how} to ${inner(where)}`;
  return `Take ${inner(how)} to ${inner(where)}`;
}

function doorHint(zone, hit, doorOf) {
  const squares = hit.squares || [hit.cell];
  const named = squares.map(([x, y]) => zone.doors?.[cellName(x, y)]).find(Boolean);
  const state = doorOf(hit.cell) || { locked: !!named?.lock, hidden: !!named?.hidden };
  if (state.hidden && !state.open) return null;
  const name = named?.name || "a door";
  const what = inner(name);
  let hint = `Open ${what}`;
  if (state.open) hint = `Go in through ${what}`;
  else if (state.locked) hint = `Try ${what} (it is locked)`;
  return { kind: "door", name: upper(name), hint, cell: hit.cell };
}

function thingHint(zone, hit) {
  const here = cellName(...hit.cell);
  const thing = zone.objects?.[here];
  const exit = zone.exits?.[here];
  if (exit) return { kind: "exit", name: thing?.name || exit.to, hint: wayOut(exit.to), cell: hit.cell };
  if (!thing || thing.secret) return null;
  return { kind: "object", name: thing.name, hint: `Look at ${inner(thing.name)}`, cell: hit.cell };
}

export function hintOf(zone, hit, doorOf = () => null) {
  if (!zone || !hit?.cell) return null;
  const door = zone.doors?.[cellName(...hit.cell)]; // a gate a set stands for is a door all the same
  if (hit.kind === "door" || (hit.kind === "set" && door)) {
    const found = doorHint(zone, hit, doorOf);
    const thing = zone.objects?.[cellName(...hit.cell)];
    return found && thing ? { ...found, name: thing.name } : found;
  }
  return thingHint(zone, hit);
}
