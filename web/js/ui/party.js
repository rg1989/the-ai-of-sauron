// The party cards, top left: portrait (a HUD picture, never on the board), name, a health bar, what each hand
// holds, the marks of spells on it ("Bless", hover: "Bless, from Nina"), and who plays it ("you" for my own seats)
// with the DM's mood with that player (ui/moods.js). Rendered from the shown state, so health changes when the
// hit is played, not before; made again only when what the cards show changes. A card carries its hero's id
// (data-hero): a click on it opens that hero's character sheet (ui/heroes/party-click.js).
//
//   renderParty(root, cards, itemName)   cards from ui/seats.js partyCards; itemName(id) -> words

import { make, clear } from "./dom.js";
import { moodMark } from "./moods.js";

function healthBar(card) {
  const bar = make("div", { className: "hp" });
  if (card.health === null) return bar;
  const fill = make("i", { style: { width: `${Math.round(card.health * 100)}%` } });
  if (card.health <= 0.3) fill.classList.add("low");
  else if (card.health <= 0.6) fill.classList.add("mid");
  bar.append(fill);
  bar.title = `${card.hp} / ${card.max_hp} HP`;
  return bar;
}

// play-1: another player's card read "Nina / Nina" (the hero, then its player of the same name).
export function whoLine(card) {
  if (card.mine && card.covered) return `you, for ${card.owner}`;
  if (card.mine) return "you";
  const owner = card.owner ? `played by ${card.owner}` : "another player";
  return card.away ? `${owner} · away` : owner;
}

// Small marks for the spells and dice on the hero (ui/effect-marks.js), each with its words on hover.
export function marksRow(marks) {
  const row = make("div", { className: "marks" });
  for (const mark of marks) {
    row.append(
      make("span", { className: `mark ${mark.kind}`, text: mark.short, attrs: { title: mark.title } }),
    );
  }
  return row;
}

// Beside a mood mark the card is narrow: the player's name alone ("Roman", not "played by Roman").
export function whoBeside(card) {
  if (card.mine || !card.owner) return whoLine(card);
  return card.away ? `${card.owner} · away` : card.owner;
}

// The DM's mood with this card's player, a small mark before its name (none at calm: docs/notes/patience-design.md).
function whoNode(card) {
  const mark = moodMark(card.mood, card.mine ? "you" : card.owner || "this player");
  const chip =
    mark && make("span", { className: `mood ${mark.mood}`, text: mark.short, attrs: { title: mark.title } });
  const words = mark ? whoBeside(card) : whoLine(card);
  return make("div", { className: "who" }, [chip, make("span", { text: words })]);
}

function cardNode(card, itemName) {
  const node = make("div", { className: "pcard" }, [
    make("div", { className: "face", style: { backgroundImage: `url("${card.portrait}")` } }),
    make("b", { text: card.name }),
    whoNode(card),
    healthBar(card),
  ]);
  if (card.holds.length) {
    node.append(make("div", { className: "holds", text: card.holds.map(itemName).join(" · ") }));
  }
  if (card.marks?.length) node.append(marksRow(card.marks));
  node.dataset.hero = card.id;
  node.setAttribute("title", `${card.name}: the character sheet`);
  node.classList.toggle("mine", card.mine);
  node.classList.toggle("away", card.away);
  node.classList.toggle("down", card.down);
  return node;
}

export function renderParty(root, cards, itemName) {
  const key = JSON.stringify(cards.map((card) => ({ ...card, holds: card.holds.map(itemName) })));
  if (root.dataset.cards === key) return;
  root.dataset.cards = key;
  clear(root);
  for (const card of cards) root.append(cardNode(card, itemName));
}
