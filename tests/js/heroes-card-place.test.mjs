// Where the hero windows' hover card stands (web/js/ui/heroes/cards.js). An item's card stands under the thing
// hovered. A spell's card in the spellbook stands beside its tile (under it, it covered the names of the shelf
// below): to the right, to the left when there is no room.
import { test } from "node:test";
import assert from "node:assert/strict";
import { placeAside, placeUnder } from "../../web/js/ui/heroes/cards.js";

const WIDE = { w: 1600, h: 1000 };
const SMALL = { w: 1280, h: 720 };
const CARD = { w: 270, h: 250 };
const tileAt = (left, top) => ({ left, top, width: 56, height: 56, right: left + 56, bottom: top + 56 });

test("an item's card stands under the thing, in the middle, inside the window; above it with no room below", () => {
  assert.deepEqual(placeUnder(tileAt(500, 300), CARD, WIDE), { left: 393, top: 364 });
  assert.deepEqual(placeUnder(tileAt(10, 300), CARD, WIDE), { left: 8, top: 364 });
  assert.deepEqual(placeUnder(tileAt(500, 800), CARD, WIDE), { left: 393, top: 542 });
});

// The critic on two screens: beside the window the card stood about 500 px from its tile. It stands next to the
// tile, as the panel's tooltip does.
test("a spell's card stands to its tile's right with a small gap, level with the tile", () => {
  assert.deepEqual(placeAside(tileAt(367, 445), CARD, WIDE), { left: 431, top: 445 });
  assert.deepEqual(placeAside(tileAt(367, 445), CARD, SMALL), { left: 431, top: 445 });
});

test("with no room at the right it stands to the tile's left; it is kept inside the page", () => {
  assert.deepEqual(placeAside(tileAt(1400, 445), CARD, WIDE), { left: 1122, top: 445 });
  assert.equal(placeAside(tileAt(367, 900), CARD, WIDE).top, WIDE.h - CARD.h - 8);
  assert.equal(placeAside(tileAt(367, 2), CARD, WIDE).top, 8);
  const narrow = { w: 300, h: 600 };
  assert.equal(placeAside(tileAt(20, 100), CARD, narrow).left, 8); // no room either side: inside the page
});
