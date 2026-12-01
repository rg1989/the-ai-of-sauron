// What a click on the board asks the server, pure. The screen never decides whether it is allowed (whose turn,
// how far, which exit is open): it asks, and a refusal's reason shows as a toast.
//
//   clickIntent(state, seat, {cell, figure, item}, exits, attack) -> null | {route, body, ask?, uses?} | {talk}
//                                                                    | {hint}
//   shutWhy(exit, state) -> why that way out cannot be taken now, or null: the zone file's `closed`, else NOT_YET
//     while the snapshot's zones_open leaves its zone out (owner, 2026-11-22: no "Go to ...?" for a way he cannot
//     take; the server still refuses it, game/rules/travel.py)
//   exitAt(exits, cell, state?) -> the way out on that square, or on a blocked square beside it (with a state)
//     exits: the shown zone file's exits [{cell, to, zone}] (ui/cells.js exitsOfZone); whether one is open is the
//     server's to say
//     attack: the panel's chosen entry ({id, aim, slots, slot}, ui/attacks.js) or null (nothing chosen, or spent)
//   An entry is chosen (docs/action-panel.md section 5.1, ui/targeting.js):
//     a figure it may be used on (a foe; the party, the hero itself too, for a heal or a buff)
//                           -> attack {seat, target, attack, slot?} with `uses: true` (one use lets go of the
//                              choice); slot only when more than one slot level could cast it
//     anything else         -> {hint}: a soft toast, never a walk, a pick-up or a journey by mistake
//   Nothing is chosen (the default action):
//     a foe                 -> attack {seat, target}: the weapon in the hand (the server's default attack);
//                              outside a fight the blow starts one and the hero acts first (docs/SPEC.md 8a)
//     a thing on the ground -> pick_up {seat, item} (outside a fight the server walks the hero up to it)
//     a person or creature outside a fight -> {talk: "<Name>, "}: the words to them start in the text box
//     an exit square        -> travel {seat, exit}, with the question to confirm first (in a fight no question:
//                              the server's reason shows at once); so is a blocked square beside it (the old
//                              well's own stones: play-2 finding 7, a click on its shaft walked the hero)
//     any other square      -> walk {seat, cell}

import { slotOfBody } from "./attacks.js";
import { LET_GO_HINT, mayTarget, targeting } from "./targeting.js";

function sameCell(a, b) {
  return Boolean(a && b && a[0] === b[0] && a[1] === b[1]);
}

function blockedAt(state, [x, y]) {
  const blocked = (state.map && state.map.blocked) || [];
  return blocked.some(([bx, by]) => bx === x && by === y);
}

function besideOf(a, b) {
  return Math.max(Math.abs(a[0] - b[0]), Math.abs(a[1] - b[1])) <= 1;
}

export const NOT_YET = "You can't go this way yet";

export function shutWhy(exit, state) {
  if (exit.closed) return exit.closed;
  const open = state && state.zones_open;
  return Array.isArray(open) && !open.includes(exit.zone) ? `${NOT_YET}.` : null;
}

export function exitAt(exits, cell, state = null) {
  const exact = exits.find((exit) => sameCell(exit.cell, cell));
  if (exact || !state || !blockedAt(state, cell)) return exact || null;
  return exits.find((exit) => besideOf(exit.cell, cell)) || null;
}

function figureOf(state, figureId) {
  return figureId ? (state.figures || []).find((f) => f.id === figureId) || null : null;
}

// The chosen entry's id, and its slot level when more than one level could cast it (docs/heroes.md section 3).
function using(body, attack) {
  body.attack = attack.id;
  const slot = slotOfBody(attack);
  if (slot !== null) body.slot = slot;
  return body;
}

// A click while an entry is chosen: it is used on the figure clicked when it may be, else nothing happens.
function aimedIntent(state, seat, pick, attack) {
  const figure = figureOf(state, pick.figure);
  if (!mayTarget(attack, figure)) return { hint: LET_GO_HINT };
  return { route: "attack", body: using({ seat, target: figure.id }, attack), uses: true };
}

// The default blow: a foe is struck with the weapon in the hand; outside a fight it starts one, the hero first.
function blowAt(state, seat, pick) {
  const figure = figureOf(state, pick.figure);
  return figure && figure.side === "foe" ? { route: "attack", body: { seat, target: figure.id } } : null;
}

function talkTo(state, figureId) {
  if (!figureId || state.fight) return null;
  const figure = (state.figures || []).find((f) => f.id === figureId);
  return figure && figure.side !== "hero" ? { talk: `${figure.name}, ` } : null;
}

// A label with the way in brackets ("The Underburrow (down the old well)") asks "Go down the old well?"; any other
// label asks "Go to <label>?".
const WAY = /\((down|up|into|through|across|over|out) ([^)]+)\)\s*$/i;

export function askFor(exit) {
  const way = WAY.exec(exit.to || "");
  const go = way ? `Go ${way[1].toLowerCase()} ${way[2]}` : `Go to ${exit.to}`;
  return `${go}? The whole party goes.`;
}

export function clickIntent(state, seat, pick, exits, attack = null) {
  if (!state || state.phase !== "play" || seat === null || seat === undefined || !pick) return null;
  if (targeting(attack)) return aimedIntent(state, seat, pick, attack);
  const blow = blowAt(state, seat, pick);
  if (blow) return blow;
  if (pick.item) return { route: "pick_up", body: { seat, item: pick.item } };
  const talk = talkTo(state, pick.figure);
  if (talk) return talk;
  return pick.cell ? groundIntent(state, seat, pick.cell, exits) : null;
}

function groundIntent(state, seat, cell, exits) {
  const exit = exitAt(exits, cell, state);
  const shut = exit && shutWhy(exit, state);
  if (shut) return { hint: shut }; // no question, no journey: why not
  if (exit && state.fight) return { route: "travel", body: { seat, exit: exit.cell } }; // the server says why not
  if (exit) return { route: "travel", body: { seat, exit: exit.cell }, ask: askFor(exit) };
  return { route: "walk", body: { seat, cell } };
}
