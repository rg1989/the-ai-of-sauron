// A tile's tooltip card on the action panel (docs/action-panel.md section 1): a styled card, not a `title`. It says
// the entry's title ("Dagger Stab": section 5.5); the cost and kind with the reach or range (an attack names its
// weapon: "Action · Dagger · melee · reach 1 square"); the roll (to hit with its parts, or the save and its DC);
// the damage with its least and most, or the healing; the area of a cone or a cube; the entry's own words; what is
// left; how to use it; and for a spent one, why. Every number is the server's (ui/attacks.js keeps them as they
// came); the card only adds a dice span ("1d8+3" is 4 to 11). It sits above its tile, inside the window.
//
//   tipOf(item, {waiting?}) -> {name, lines: [{key, text}]}   waiting: whose turn it is when it is not mine
//     keys in order: cost, roll, save, damage, math, area, about, left, aim, why
//   diceSpan("3 x 1d4+1") -> [6, 15] | null
//   placeTip(anchor {left, top, width, height}, size {w, h}, view {w, h}) -> {left, top}
//   makeTip(root) -> {show(item, anchorNode, {waiting?, tint?, above?}), hide()}   root: where the card lives
//     (document.body); above: a node the card stays above (the panel), else the tile itself

import { make, clear } from "./dom.js";
import { aimOf } from "./attacks.js";
import { shapeWords } from "./area-preview.js";

const MARGIN = 8; // px the card keeps from the window's sides and from its tile
const COSTS = { action: "Action", bonus: "Bonus action", free: "Free" };
const ABILITIES = {
  str: "Strength",
  dex: "Dexterity",
  con: "Constitution",
  int: "Intelligence",
  wis: "Wisdom",
  cha: "Charisma",
};
const AIMS = {
  foe: "Click it, then click a foe",
  friend: "Click it, then click a friend",
  self: "Click to use it",
};
const DICE = /^(?:(\d+)\s*x\s*)?(\d+)d(\d+)\s*(?:([+-])\s*(\d+))?$/;

const signed = (n) => (n < 0 ? `${n}` : `+${n}`);
const squares = (n) => `${n} ${n === 1 ? "square" : "squares"}`;
const capital = (text) => text.charAt(0).toUpperCase() + text.slice(1);

export function diceSpan(dice) {
  const found = DICE.exec(String(dice || "").trim());
  if (!found) return null;
  const times = Number(found[1] || 1);
  const count = Number(found[2]);
  const bonus = found[4] ? Number(`${found[4]}${found[5]}`) : 0;
  const least = Math.max(0, count + bonus);
  return [times * least, times * Math.max(0, count * Number(found[3]) + bonus)];
}

// The weapon of an attack, from the entry's name ("thrown dagger", "dagger (off hand)", "unarmed strike").
function weaponName(item) {
  const plain = String(item.name || "")
    .replace(/^thrown /i, "")
    .replace(/ \(off hand\)$/i, "");
  return plain.replace(/(^|[\s-])([a-z])/g, (found, gap, letter) => gap + letter.toUpperCase());
}

function weaponWords(item) {
  const how = item.kind === "ranged" ? "ranged" : "melee";
  return [weaponName(item), how].filter(Boolean).join(" · ");
}

function kindWords(item) {
  if (item.group === "weapon") return weaponWords(item);
  if (item.group === "cantrip") return "Cantrip";
  if (item.group === "spell") return `Spell, level ${item.level || 1}`;
  if (item.group === "common") return "Common move";
  return "Class feature";
}

function reachWords(item) {
  if (item.range > 0) return `range ${squares(item.range)}`;
  if (item.reach > 0) return `reach ${squares(item.reach)}`;
  return "";
}

function costLine(item) {
  return [COSTS[item.cost] || COSTS.action, kindWords(item), reachWords(item)].filter(Boolean).join(" · ");
}

// [label, number | null] pairs in words: a dice part is its label, the base of a DC its plain number.
function partsOf(parts) {
  return (parts || []).map(([label, n]) => {
    if (n === null || n === undefined) return label;
    return label === "Base" ? `${label} ${n}` : `${label} ${signed(n)}`;
  });
}

// An old snapshot gives a feature or a heal "to_hit": 0; only an attack roll says it.
const ROLLED = new Set(["attack", ""]);

function rollLine(item) {
  if (item.to_hit === null || !ROLLED.has(item.roll)) return "";
  const parts = partsOf(item.math.to_hit);
  return `To hit ${signed(item.to_hit)}${parts.length ? ` (${parts.join(", ")})` : ""}`;
}

function saveLine(item) {
  if (!item.save) return "";
  const parts = partsOf(item.math.dc);
  const name = (id) => ABILITIES[id] || id;
  const ability = item.save.or
    ? `${name(item.save.ability)} or ${name(item.save.or)} (its better)`
    : name(item.save.ability);
  return `${ability} save, DC ${item.save.dc}${parts.length ? ` (${parts.join(", ")})` : ""}`;
}

function damageLine(item) {
  if (!item.damage) return "";
  const span = diceSpan(item.damage);
  const range = span ? ` (${span[0]} to ${span[1]})` : "";
  if (item.heals || item.roll === "heal") return `Heals ${item.damage}${range}`;
  return `${[item.damage, item.type].filter(Boolean).join(" ")}${range}`;
}

function mathLine(item) {
  const parts = partsOf(item.math.damage);
  return parts.length > 1 ? `Damage: ${parts.join(", ")}` : "";
}

function areaLine(item) {
  if (!item.shape) return "";
  return `${shapeWords(item.shape)} from you: everyone in the lit squares is caught, friends too`;
}

function whyLine(item, waiting) {
  if (waiting) return `${waiting}: wait for yours.`;
  return item.spent && item.why ? `${item.why}.` : "";
}

export function tipOf(item, { waiting = "" } = {}) {
  const usable = !waiting && !item.spent;
  const lines = [
    ["cost", costLine(item)],
    ["roll", rollLine(item)],
    ["save", saveLine(item)],
    ["damage", damageLine(item)],
    ["math", mathLine(item)],
    ["area", areaLine(item)],
    ["about", item.about],
    ["left", item.note],
    ["aim", usable ? AIMS[aimOf(item)] : ""],
    ["why", whyLine(item, waiting)],
  ];
  return {
    name: capital(String(item.title || item.name || "")),
    lines: lines.filter(([, text]) => text).map(([key, text]) => ({ key, text })),
  };
}

function clamp(value, least, most) {
  return Math.max(least, Math.min(most, value));
}

export function placeTip(anchor, size, view) {
  const middle = anchor.left + anchor.width / 2 - size.w / 2;
  const left = clamp(Math.round(middle), MARGIN, view.w - size.w - MARGIN);
  const above = anchor.top - size.h - MARGIN;
  const top = above >= MARGIN ? above : anchor.top + anchor.height + MARGIN;
  return { left, top: clamp(Math.round(top), MARGIN, Math.max(MARGIN, view.h - size.h - MARGIN)) };
}

// The tile's box, raised to the top of `above` (the panel): the card never covers a tile or what is left this turn.
function anchorOf(node, above) {
  const box = node.getBoundingClientRect();
  if (!above) return box;
  const top = above.getBoundingClientRect().top;
  return { left: box.left, width: box.width, top, height: box.top + box.height - top };
}

export function makeTip(root) {
  const card = make("div", { className: "panel-tip", attrs: { role: "tooltip" } });
  card.hidden = true;
  root.append(card);

  function show(item, anchorNode, options = {}) {
    const tip = tipOf(item, options);
    clear(card);
    card.append(make("b", { className: "tip-name", text: tip.name }));
    for (const line of tip.lines) card.append(make("div", { className: `tip-${line.key}`, text: line.text }));
    card.style.setProperty("--tint", options.tint || "");
    card.hidden = false;
    const box = card.getBoundingClientRect();
    const view = { w: globalThis.innerWidth, h: globalThis.innerHeight };
    const at = placeTip(anchorOf(anchorNode, options.above), { w: box.width, h: box.height }, view);
    card.style.left = `${at.left}px`;
    card.style.top = `${at.top}px`;
  }

  return { show, hide: () => (card.hidden = true), card };
}
