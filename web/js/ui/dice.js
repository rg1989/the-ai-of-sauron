// The roll card: a sheet of parchment over the board with the dice, the bonus, the total, what it had to beat,
// the verdict stamped on (HIT / MISS / SAVED / FAILED / Success / Failure), the damage and the words a feature
// adds (Sneak Attack, a mastery, Bardic Inspiration). A saving throw says which ability under the title. What it says comes from ui/roll-text.js.
//
//   makeRollCard(root) -> {show(beat), hide()}

import { make, clear } from "./dom.js";
import { rollCard } from "./roll-text.js";

function mathRow(card) {
  const dice = card.dice.map((n) => make("span", { className: "die", text: String(n) }));
  const parts = [...dice];
  if (card.bonus) parts.push(make("span", { text: card.bonus }));
  parts.push(make("span", { text: "=" }), make("span", { className: "total", text: String(card.total) }));
  if (card.against) parts.push(make("span", { text: `vs ${card.against}` }));
  return make("div", { className: "rc-math" }, parts);
}

export function makeRollCard(root) {
  function show(beat) {
    const card = rollCard(beat);
    clear(root);
    root.append(make("div", { className: "rc-title", text: card.title }));
    if (card.sub) root.append(make("div", { className: "rc-sub", text: card.sub }));
    root.append(mathRow(card), make("div", { className: `verdict ${card.tone}`, text: card.verdict }));
    // only when damage was dealt: a null handed to append() is written out as the word "null"
    if (card.damage) root.append(make("div", { className: "damage", text: card.damage }));
    for (const note of card.notes) root.append(make("div", { className: "rc-note", text: note }));
    root.hidden = false;
    // restart the opening animation for a card that follows another
    root.style.animation = "none";
    void root.offsetWidth;
    root.style.animation = "";
  }

  function hide() {
    root.hidden = true;
  }

  return { show, hide };
}
