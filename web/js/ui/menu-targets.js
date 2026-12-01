// What was right-clicked on the page (docs/action-panel.md section 5.2), read from the element under the pointer:
// a tile of the action panel (its data-id: ui/panel-tiles.js), the panel's Sneak tile, a spell in the spellbook
// (the tile's data-spell and the book's data-hero: ui/heroes/spellbook-view.js), the panel's portrait (my hero), a
// party card (its data-hero: ui/party.js). Anything else on the page has no menu: the browser's own stays off all
// the same, except in a text box. The board's own things come from the board (ui/board-view.js onMenu).
//
//   targetOf(node, {hero}) -> target | null   node: the event's target; hero: the hero the panel shows, or null
//     target: {kind: "tile", id} | {kind: "sneak"} | {kind: "spell", hero, id} | {kind: "hero", id}
//     (ui/menu-rows.js, ui/menu-tile-rows.js)
//   keepsBrowserMenu(node) -> bool            a text box: the browser's menu has Paste and the spelling
//   isInventoryItem(node) -> bool             a thing of the inventory: its own menu opens (heroes/gear-wiring.js)

const TEXT_BOXES = ["INPUT", "TEXTAREA"];

function parentOf(node) {
  return node.parentNode || node.parent || null;
}

// The nearest element from `node` upward that passes the test, or null.
function up(node, test) {
  for (let at = node; at; at = parentOf(at)) {
    if (at.classList && test(at)) return at;
  }
  return null;
}

const hasClass = (name) => (node) => node.classList.contains(name);

export function keepsBrowserMenu(node) {
  if (!node || !node.tagName) return false;
  return TEXT_BOXES.includes(node.tagName) || Boolean(node.isContentEditable);
}

export function isInventoryItem(node) {
  return Boolean(node && up(node, hasClass("usable")));
}

function tileTarget(tile) {
  const book = up(tile, hasClass("sb-book"));
  if (book) {
    const id = tile.dataset.spell;
    return id && book.dataset.hero ? { kind: "spell", hero: book.dataset.hero, id } : null;
  }
  if (tile.classList.contains("sneak")) return { kind: "sneak" };
  if (tile.classList.contains("info") || !tile.dataset.id) return null;
  return { kind: "tile", id: tile.dataset.id };
}

export function targetOf(node, { hero = null } = {}) {
  if (!node) return null;
  const tile = up(node, hasClass("tile"));
  if (tile) return tileTarget(tile);
  const card = up(node, (at) => at.classList.contains("pcard") && Boolean(at.dataset.hero));
  if (card) return { kind: "hero", id: card.dataset.hero };
  const portrait = up(node, (at) => at.classList.contains("hero") && at.tagName === "BUTTON");
  return portrait && hero ? { kind: "hero", id: hero } : null;
}
