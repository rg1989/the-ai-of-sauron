// The action cursors, pure: what the pointer is over and what a click would do pick the cursor and the icon in the
// hover label (the owner, 2026-11-14: "if I hover over a door it would show an opening and closing door ... for
// looting something, for inspecting something, it should be the icons reflecting the action"). One registry: adding
// an action later is one entry in ACTIONS (and its icons in web/img/cursors/). The screen never decides whether a
// click is allowed (the server answers it); the cursor only says what the click asks for.
//
//   ACTIONS                       action -> {icon, hotspot: [x, y] at 32 px, fallback: a CSS cursor keyword}
//   actionOf(found, {state, seat, attack}) -> action | null
//     found: the hover's {kind: "figure" | "item" | "door" | "exit" | "object", id?, cell?} or {kind: "ground",
//     cell, walkable} (ui/board-view.js, ui/walkable.js) | null; state: the latest snapshot; seat: my seat id (null:
//     watching: the plain cursor); attack: the panel's chosen entry {id, group, aim, spent}, or null. With nothing
//     chosen the action is the default one of a left click. While an entry is chosen (docs/action-panel.md section
//     5.1, ui/targeting.js) the pointer is its reticle: "cast" (a spell) or "aim" (a weapon attack, a common move)
//     over a figure it may be used on, "no" over one it may not, the dim reticle ("castIdle", "aimIdle") over the
//     ground and everything else that is no figure
//   cursorOf(action) -> the CSS cursor value ("" for none): url(/img/cursors/<icon>.png) x y, <fallback>
//   iconOf(action) -> the label's icon url (48 px), or null

export const ACTIONS = {
  attack: { icon: "attack", hotspot: [3, 3], fallback: "crosshair" }, // a sword: its point is the hotspot
  talk: { icon: "talk", hotspot: [16, 15], fallback: "pointer" }, // a speech bubble: its middle
  door: { icon: "door", hotspot: [16, 16], fallback: "pointer" }, // a door opening
  pickup: { icon: "pickup", hotspot: [16, 16], fallback: "grab" }, // a hand taking
  look: { icon: "look", hotspot: [13, 13], fallback: "zoom-in" }, // a magnifying glass: the middle of its lens
  go: { icon: "go", hotspot: [16, 16], fallback: "pointer" }, // an arch with an arrow
  walk: { icon: "walk", hotspot: [16, 16], fallback: "pointer" }, // footsteps
  no: { icon: "no", hotspot: [16, 16], fallback: "not-allowed" }, // a barred circle
  heal: { icon: "heal", hotspot: [16, 16], fallback: "pointer" }, // a heart with a plus (tools/playthrough/draw_heal_cursor.py)
  // the targeting cursors of a chosen entry (tools/playthrough/draw_target_cursors.py): the middle is the hotspot
  cast: { icon: "cast", hotspot: [16, 16], fallback: "crosshair" }, // a rune ring: a spell
  aim: { icon: "aim", hotspot: [16, 16], fallback: "crosshair" }, // a crosshair with a blade: an attack, a move
  castIdle: { icon: "cast-dim", hotspot: [16, 16], fallback: "crosshair" }, // the same, dim: no target here
  aimIdle: { icon: "aim-dim", hotspot: [16, 16], fallback: "crosshair" },
};

import { mayTarget, reticleOf, targeting } from "./targeting.js";

const ICONS = "/img/cursors/";

function heroOf(state, seat) {
  const mine = (state.seats || []).find((s) => s.id === seat);
  return mine ? (state.figures || []).find((f) => f.id === mine.hero) || null : null;
}

function near(a, b) {
  return Math.max(Math.abs(a[0] - b[0]), Math.abs(a[1] - b[1])) <= 1;
}

// With nothing chosen: a foe is struck with the weapon in the hand, unless the action is used; in a fight nobody
// else is clicked; outside one a hero is walked over to and anybody else talked to.
function figureAction(state, found, hero) {
  const figure = (state.figures || []).find((f) => f.id === found.id);
  if (!figure || figure.id === hero.id) return "no";
  if (figure.side === "foe") return state.fight && state.fight.action_used ? "no" : "attack";
  if (state.fight) return "no";
  return figure.side === "hero" ? "walk" : "talk";
}

// An entry is chosen: its reticle on a figure it may be used on, "no" on any other, dim where no figure is.
function aimedAction(state, found, attack) {
  const reticle = reticleOf(attack);
  if (found.kind !== "figure") return `${reticle}Idle`;
  const figure = (state.figures || []).find((f) => f.id === found.id);
  return mayTarget(attack, figure) ? reticle : "no";
}

function itemAction(state, found, hero) {
  const lying = (state.ground || []).find((g) => g.id === found.id);
  if (!lying) return "no";
  return !state.fight || near(lying.cell, hero.cell) ? "pickup" : "no";
}

const BY_KIND = {
  figure: figureAction,
  item: itemAction,
  door: () => "door",
  exit: (state, found) => (state.fight || found.shut ? "no" : "go"), // shut: ui/board-pointer.js
  object: () => "look",
  ground: (state, found) => (found.walkable ? "walk" : "no"),
};

// My hero when this screen plays in a game in play, else null (a watcher, a lobby: the plain cursor).
function playing(state, seat) {
  if (!state || (state.phase && state.phase !== "play") || seat === null || seat === undefined) return null;
  return heroOf(state, seat);
}

export function actionOf(found, { state, seat, attack = null }) {
  const hero = playing(state, seat);
  if (!hero) return null;
  const byKind = found ? BY_KIND[found.kind] : null;
  if (!byKind) return "no";
  if (state.fight && state.fight.current !== hero.id) return "no"; // not my turn: a click asks for nothing
  if (targeting(attack)) return aimedAction(state, found, attack);
  return byKind(state, found, hero);
}

export function cursorOf(action) {
  const entry = ACTIONS[action];
  if (!entry) return "";
  if (!entry.icon) return entry.fallback;
  const [x, y] = entry.hotspot;
  return `url(${ICONS}${entry.icon}.png) ${x} ${y}, ${entry.fallback}`;
}

export function iconOf(action) {
  const entry = ACTIONS[action];
  return entry && entry.icon ? `${ICONS}${entry.icon}-48.png` : null;
}
