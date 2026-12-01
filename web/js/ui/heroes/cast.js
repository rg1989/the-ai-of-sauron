// Casting a spell or using a feature outside a fight, from the character sheet (the old game cast its heals and
// buffs from its panel out of a fight; here the sheet does): a spell or a feature whose roll is a heal or a buff and
// which aims at a friend or at the hero itself, from the hero's turn-bar entries (figure.attacks). In a fight the
// turn bar does it, so the sheet offers nothing then. Action Surge and Steady Aim act on the hero's turn only, so
// they are never offered outside a fight. A friend's spell asks "On whom?" with the party's heroes; the slot goes
// with the command only when the player chose among several levels (ui/attacks.js slotOfBody). The server judges.
//
//   castables(figure, state) -> Map id -> {id, name, verb: "Cast" | "Use", aim, slots, spent, why, note}
//   castTargets(state) -> [{id, name, hp, max}]     the heroes of the seats, in seat order
//   castWho(item, figure) -> hero id | null          the target when nothing need be asked
//   castBody(item, target, slot) -> {attack, target, slot?}

import { attackItems, slotOfBody } from "../attacks.js";

const TURN_ONLY = new Set(["action-surge", "steady-aim"]);
const ROLLS = new Set(["heal", "buff"]);
const GROUPS = new Set(["spell", "cantrip", "feature"]);

function castable(attack, item) {
  if (TURN_ONLY.has(attack.id)) return false;
  if (!ROLLS.has(attack.roll)) return false;
  return GROUPS.has(item.group) && (item.aim === "friend" || item.aim === "self");
}

export function castables(figure, state) {
  const found = new Map();
  if (!figure || !state || state.fight) return found;
  const items = attackItems(figure, null);
  figure.attacks.forEach((attack, i) => {
    const item = items[i];
    if (!castable(attack, item)) return;
    found.set(item.id, {
      id: item.id,
      name: item.name,
      verb: item.group === "feature" ? "Use" : "Cast",
      aim: item.aim,
      slots: item.slots,
      spent: attack.left === 0,
      why: attack.left === 0 ? "None left" : "",
      note: item.note,
    });
  });
  return found;
}

export function castTargets(state) {
  const figures = new Map((state.figures || []).map((f) => [f.id, f]));
  return (state.seats || [])
    .map((seat) => figures.get(seat.hero))
    .filter(Boolean)
    .map((f) => ({ id: f.id, name: f.name, hp: f.hp, max: f.max_hp }));
}

export function castWho(item, figure) {
  if (item.aim !== "self" || item.slots.length > 1) return null;
  return figure.id;
}

export function castBody(item, target, slot) {
  const body = { attack: item.id, target };
  const chosen = slotOfBody({ slots: item.slots, slot });
  if (chosen !== null) body.slot = chosen;
  return body;
}
