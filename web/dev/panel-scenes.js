// The action panel's scenes on web/dev/heroes-play.html (docs/action-panel.md): the heroes' entries outside a
// fight, Roman's slots of levels 1 and 2, and the query's states: slots spent, marks, the DM's ready replies, a
// closed floor. A stand-in for looks only.
//
//   readyHeroes(state) -> state           entries outside a fight, no marks, Roman's slots
//   panelScene(state, query) -> state     slots=spent, marks=dodging,hidden, replies=1, floor=closed

import { REPLIES, ROMAN_SLOTS, entriesOf } from "./fixtures/panel-entries.js";

function heroOf(state, id) {
  return state.figures.find((f) => f.id === id);
}

export function readyHeroes(state) {
  for (const figure of state.figures) {
    figure.attacks = entriesOf(figure.id, false);
    figure.marks = [];
  }
  heroOf(state, "roman").sheet.spellcasting.slots = ROMAN_SLOTS.map((slot) => ({ ...slot }));
  state.replies = [];
  state.floor = { open: true };
  return state;
}

// Roman's level 1 slots gone and a slot used this turn: his levelled spells grey, the level heads say so.
function slotsSpent(state) {
  const roman = heroOf(state, "roman");
  roman.sheet.spellcasting.slots = [
    { level: 1, max: 4, left: 0 },
    { level: 2, max: 2, left: 1 },
  ];
  for (const entry of roman.attacks) {
    if (entry.group !== "spell") continue;
    entry.left = 1; // the one slot of level 2 left casts either level
    entry.slots = [2];
  }
  if (state.fight) state.fight.slotted = true;
}

function marksOn(state, keys) {
  const id = state.fight ? state.fight.current : "roman";
  const hero = heroOf(state, id) || heroOf(state, "roman");
  hero.marks = keys;
  if (hero.id === "roman") hero.sheet.spellcasting.concentrating = "mage-armor";
}

export function panelScene(state, query) {
  if (query.get("slots") === "spent") slotsSpent(state);
  if (query.get("marks")) marksOn(state, query.get("marks").split(","));
  if (query.get("replies") === "1") state.replies = [...REPLIES];
  if (query.get("floor") === "closed") state.floor = { open: false, why: "The DM is speaking." };
  if (query.get("moves")) state.fight.move_left = Number(query.get("moves"));
  return state;
}
