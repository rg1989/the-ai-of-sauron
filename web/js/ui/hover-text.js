// What the thing under the pointer is called and what a click on it does, pure (the owner, 2026-11-14: "it should
// say the name of the object somewhere on screen"). One rule for everything a player can use or talk to: the
// figures and the things lying on the ground (web/js/board/figures/ figures.hover), the doors, ways out and named
// objects (web/js/board/ board.hover, which brings its own hint). A screen that plays no seat (watching) shows
// names only. The screen never decides whether a click is allowed: the server answers it.
//
//   hoverText(found, {state, seat, attack, shift}) -> {name, hint, action, feels?, marks?, watch?} | null  feels:
//     how a figure feels about the party once it has a view, "likes you" (docs/decisions.md section 5, any screen),
//     and a mature act's bonds of that person, "likes you; warm toward Roman" (ui/bonds.js);
//     marks: "Bless, from Nina"; watch: a hostile's line "Hold Shift: what it sees" (docs/sight-and-sneak.md section 5), for a
//     seat, only while Shift is up (shift: it is held, the board shows the answer)
//     found: {kind: "figure" | "item", id, name} | {kind: "door" | "exit" | "object", name, hint} | {kind:
//     "ground", cell, walkable} | null; state: the latest snapshot; seat: my seat id (null: watching); attack: the
//     panel's chosen entry {id, name, title, aim, heals, areas?} or null: while one is chosen a figure it may be used on says so in its title ("Fire Bolt on Nib"), a foe a cone or cube cannot reach is out of reach, and a thing, a door or a way out promises nothing (ui/targeting.js). action: what a click asks for (ui/cursors.js: the cursor and the label's
//     icon); the ground and nothing have no name (no label, only the cursor)
//   feelsWords(feels) -> "likes you" for 0..4, "" for null

import { actionOf } from "./cursors.js";
import { marksLine } from "./effect-marks.js";
import { outOfReach } from "./area-preview.js";
import { mayTarget, targeting } from "./targeting.js";
import { bondWords } from "./bonds.js";
import { NOT_YET } from "./clicks.js";

const SHUT_IN_FIGHT = "Not while a fight is on"; // a way out in a fight (play-3 h10: it still said "Go down...")
export const WATCH_LINE = "Hold Shift: what it sees";
const FEELS = ["hates you", "dislikes you", "neutral towards you", "likes you", "loves you"];

export function feelsWords(feels) {
  return Number.isInteger(feels) ? FEELS[feels] || "" : "";
}

function distance(a, b) {
  return Math.max(Math.abs(a[0] - b[0]), Math.abs(a[1] - b[1]));
}

function heroOf(state, seat) {
  const mine = (state.seats || []).find((s) => s.id === seat);
  return mine ? (state.figures || []).find((f) => f.id === mine.hero) || null : null;
}

// An entry is chosen (docs/action-panel.md section 5.1): what a click on this figure would do with it, in the
// entry's own title ("Fire Bolt on Nib", "Heal Nina"); nothing for a figure it may not be used on, but a foe a
// chosen cone or cube cannot reach says so (docs/heroes.md section 8).
function aimedHint(attack, figure) {
  const title = attack.title || attack.name;
  if (figure.side === "foe" && outOfReach(attack, figure.id)) return `Out of reach of ${title}`;
  if (!mayTarget(attack, figure)) return "";
  return attack.heals ? `Heal ${figure.name}` : `${title} on ${figure.name}`;
}

function figureHint(state, figure, hero, attack) {
  if (!hero) return "";
  const fight = state.fight;
  if (fight && fight.current !== hero.id) return "";
  if (targeting(attack)) return aimedHint(attack, figure);
  if (figure.id === hero.id) return "";
  if (figure.side === "foe") return `Attack ${figure.name}`;
  if (fight) return "";
  return figure.side === "hero" ? `Walk over to ${figure.name}` : `Talk to ${figure.name}`;
}

function itemHint(state, lying, name, hero) {
  if (!hero || !lying) return "";
  if (distance(lying.cell, hero.cell) <= 1) return `Pick up the ${name}`;
  return state.fight ? `Pick up the ${name} (walk next to it first)` : `Walk over and pick up the ${name}`;
}

function heroOfSeat(state, seat) {
  return seat === null || seat === undefined ? null : heroOf(state, seat);
}

// My own hero has no label, its plate names it (play-3 finding 15), unless a chosen heal or buff may be used on it:
// then it says so, as over a friend ("Heal Roman").
function figureNamed(found, state, hero, attack) {
  const figure = (state.figures || []).find((f) => f.id === found.id);
  const hint = figure ? figureHint(state, figure, hero, attack) : "";
  if (hero && found.id === hero.id && !hint) return { name: "", hint: "" };
  return { name: found.name, hint };
}

// A thing on the ground, a door, a way out or a named object: its name and what a click on it does.
function thingNamed(found, state, hero) {
  if (found.kind === "item") {
    const lying = (state.ground || []).find((g) => g.id === found.id);
    return { name: found.name, hint: itemHint(state, lying, found.name, hero) };
  }
  if (found.kind === "exit" && found.shut && hero) return { name: found.name, hint: NOT_YET };
  if (found.kind === "exit" && state.fight && hero) return { name: found.name, hint: SHUT_IN_FIGHT };
  return { name: found.name, hint: hero ? found.hint || "" : "" };
}

function named(found, state, hero, attack) {
  if (!found || found.kind === "ground") return { name: "", hint: "" };
  if (found.kind === "figure") return figureNamed(found, state, hero, attack);
  if (hero && targeting(attack)) return { name: found.name, hint: "" }; // a click here uses nothing
  return thingNamed(found, state, hero);
}

// The spells and dice on a figure ("Bless, from Nina"), any side; absent when it carries none.
function withMarks(shown, found, state) {
  if (found?.kind !== "figure") return shown;
  const figure = (state.figures || []).find((f) => f.id === found.id);
  const marks = marksLine(figure, state);
  return marks ? { ...shown, name: shown.name || found.name, marks } : shown;
}

// How a figure feels about the party, once it has a view, and in a mature act its bonds with the heroes
// (ui/bonds.js: "warm toward Roman"); every screen shows them.
function withFeels(shown, found, state) {
  if (found?.kind !== "figure") return shown;
  const figure = (state.figures || []).find((f) => f.id === found.id);
  const words = [feelsWords(figure?.feels), bondWords(state, found.id)].filter(Boolean).join("; ");
  return words ? { ...shown, name: shown.name || found.name, feels: words } : shown;
}

// A hostile under the pointer of a screen that plays a seat: Shift shows what it watches (ui/sight-watch.js).
function withWatch(shown, found, state, hero, shift) {
  if (!hero || shift || found?.kind !== "figure") return shown;
  const figure = (state.figures || []).find((f) => f.id === found.id);
  if (!figure || figure.side !== "foe") return shown;
  return { ...shown, name: shown.name || found.name, watch: WATCH_LINE };
}

export function hoverText(found, { state, seat, attack = null, shift = false }) {
  if (!state) return null;
  const hero = heroOfSeat(state, seat);
  const shown = { ...named(found, state, hero, attack), action: actionOf(found, { state, seat, attack }) };
  const marked = withMarks(withFeels(shown, found, state), found, state);
  return withWatch(marked, found, state, hero, shift);
}
