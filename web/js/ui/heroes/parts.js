// Small page parts the character sheet and the inventory share: signed numbers, an item's icon (web/icons/, the
// old game's pictures; "purse" when the item names none or its file is missing), pips for uses and slots, a
// titled section, a number box.
//
//   signed(n) -> "+2" | "-1"          iconUrl(name) -> "/icons/<name>.jpg"
//   icon(name, className?) -> <img>   pips(left, max, className?) -> <span> of max dots, `left` of them full
//   section(title, children, className?) -> <section>      stat(value, label, className?) -> <div>
//   backWords(uses) -> "back after a long rest" | "1 back after a short rest, all after a long rest" | ...

import { make } from "../dom.js";

const FALLBACK = "purse";

export function signed(n) {
  return n >= 0 ? `+${n}` : `${n}`;
}

export function iconUrl(name) {
  return `/icons/${name || FALLBACK}.jpg`;
}

export function icon(name, className = "") {
  const img = make("img", { className, attrs: { alt: "", src: iconUrl(name), draggable: "false" } });
  img.addEventListener("error", () => {
    if (!img.src.endsWith(`/${FALLBACK}.jpg`)) img.src = iconUrl(FALLBACK);
  });
  return img;
}

export function pips(left, max, className = "pips") {
  const row = make("span", { className, attrs: { "aria-label": `${left} of ${max}` } });
  for (let i = 0; i < max; i += 1) row.append(make("i", { className: i < left ? "full" : "spent" }));
  return row;
}

export function section(title, children, className = "") {
  return make("section", { className }, [make("h4", { text: title }), ...children]);
}

export function stat(value, label, className = "") {
  return make("div", { className: `sh-stat ${className}`.trim() }, [
    make("b", { text: String(value) }),
    make("span", { text: label }),
  ]);
}

// A feature's uses: pips and "1 of 2" for a few uses; a pool of hit points (Lay on Hands) in words only.
const POOLS = { "lay-on-hands": "hit points" };

export function usesLine(id, uses) {
  const pool = POOLS[id];
  const count = pool ? `${uses.left} of ${uses.max} ${pool}` : `${uses.left} of ${uses.max}`;
  return { pips: !pool, text: `${count} · ${backWords(uses)}` };
}

export function backWords(uses) {
  if (uses.back !== "short") return "back after a long rest";
  if (typeof uses.short === "number") return `${uses.short} back after a short rest, all after a long rest`;
  return "back after a short rest";
}
