// Sneak in words, pure (docs/sight-and-sneak.md sections 2 and 5; the owner's choice, 2026-11-17: "Sneaking, a hero
// walks slower and a foe notices it only in the near half of its cone. Walking normally, a foe also hears it within
// 2 squares all round, even from behind."). The panel's Sneak tile is an entry like the others, so its card says
// what it does (ui/panel-tip.js); the panel's marks and the party card say "Sneaking" while the snapshot's hero
// has `sneaking: true`.
//
//   sneakItem(on, key) -> the Sneak tile's entry   key: its key (core/keymap.js), or null when it has none
//   sneakMarks(figure) -> [{key: "sneaking", text: "Sneaking"}] for the panel's marks, else []
//   sneakCardMarks(figure) -> [{key, short, title, kind: "sneak"}] for the party card, else []
//   SNEAK_LINE   the words on hover

import { keyName } from "../core/keymap.js";

export const SNEAK_LINE = "Sneaking: slow and quiet. A foe notices you only in the near half of its sight.";
const ABOUT =
  "Walk slowly and quietly: a foe notices you only in the near half of its sight, and does not hear you. " +
  "Walking normally, a foe also hears you within 2 squares, even from behind. " +
  "Hold Shift over a foe to see what it watches. In a fight there is no sneaking.";

function noteOf(on, key) {
  const how = key ? `Click or press ${keyName(key)}` : "Click";
  return on ? `${how} to walk normally.` : `${how} to sneak.`;
}

export function sneakItem(on, key) {
  return {
    id: "sneak",
    name: on ? "Sneak (on)" : "Sneak",
    group: "common",
    kind: "move",
    cost: "free",
    aim: "info",
    left: null,
    spent: false,
    to_hit: null,
    math: {},
    about: ABOUT,
    note: noteOf(on, key),
    on: Boolean(on),
  };
}

export function sneakMarks(figure) {
  return figure && figure.sneaking ? [{ key: "sneaking", text: "Sneaking" }] : [];
}

export function sneakCardMarks(figure) {
  if (!figure || !figure.sneaking) return [];
  return [{ key: "sneaking", short: "Sneaking", title: SNEAK_LINE, kind: "sneak" }];
}
