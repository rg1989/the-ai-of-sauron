// The free part of the screen (ui/free-area.js): the canvas less the page parts over it, measured from the page.
// Each part is cut away from the side where it costs the least of what is left: the top band from the top, the turn
// bar and the composer from the bottom, the party cards from the left (or the top, when that costs less), the roll
// card from the right.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { beatArea, freeArea, pageBoxes } from "../../web/js/ui/free-area.js";

const size = { w: 1440, h: 900 };
const GAP = 8;
const free = (boxes) => freeArea(size, boxes, GAP);

test("with nothing over the canvas the whole canvas is free", () => {
  assert.deepEqual(free([]), { l: 0, t: 0, r: 1440, b: 900 });
});

test("the zone title and the initiative strip cut the top; the turn bar and the composer the bottom", () => {
  const area = free([
    { l: 570, t: 16, r: 870, b: 52 },
    { l: 520, t: 60, r: 920, b: 104 },
    { l: 220, t: 700, r: 1220, b: 884 },
  ]);
  assert.deepEqual(area, { l: 0, t: 104 + GAP, r: 1440, b: 700 - GAP });
});

test("the party cards come off the left when that costs less than the top", () => {
  const area = free([
    { l: 16, t: 16, r: 230, b: 430 },
    { l: 570, t: 16, r: 870, b: 104 },
  ]);
  assert.equal(area.l, 230 + GAP);
  assert.equal(area.t, 104 + GAP);
});

test("short party cards under a deep top band come off the top", () => {
  const area = free([
    { l: 570, t: 16, r: 870, b: 140 },
    { l: 16, t: 16, r: 230, b: 160 },
  ]);
  assert.equal(area.l, 0);
  assert.equal(area.t, 160 + GAP);
});

test("the roll card at the right comes off the right", () => {
  const area = free([{ l: 1100, t: 330, r: 1412, b: 500 }]);
  assert.deepEqual(area, { l: 0, t: 0, r: 1100 - GAP, b: 900 });
});

test("a part off the canvas, or of no size, cuts nothing", () => {
  assert.deepEqual(free([{ l: 1500, t: 10, r: 1800, b: 900 }]), { l: 0, t: 0, r: 1440, b: 900 });
  assert.deepEqual(free([{ l: 100, t: 100, r: 100, b: 300 }]), { l: 0, t: 0, r: 1440, b: 900 });
});

// After-slice critic finding 2: a foe 29 px from the window's left edge counted as on the free part.
test("an edge is kept clear of the canvas's own sides", () => {
  assert.deepEqual(freeArea(size, [], GAP, 40), { l: 40, t: 40, r: 1400, b: 860 });
  const area = freeArea(size, [{ l: 220, t: 700, r: 1220, b: 884 }], GAP, 40);
  assert.deepEqual(area, { l: 40, t: 40, r: 1400, b: 700 - GAP });
});

// A page of fake nodes for pageBoxes: each with its box (canvas pixels), hidden or not, its opacity.
// A node counts each time it is unhidden (`shown`); a hidden one is inside "[hidden]" (closest), as on a page.
function nodeOf(part) {
  const node = {
    hidden: Boolean(part.hidden),
    shown: 0,
    opacity: part.opacity ?? 1,
    getBoundingClientRect: () => ({ left: part.l, top: part.t, right: part.r, bottom: part.b }),
  };
  node.closest = (selector) => (selector === "[hidden]" && node.hidden ? node : null);
  return new Proxy(node, {
    set(target, key, value) {
      if (key === "hidden" && !value) target.shown += 1;
      target[key] = value;
      return true;
    },
  });
}

function pageOf(parts) {
  const nodes = Object.fromEntries(Object.entries(parts).map(([selector, part]) => [selector, nodeOf(part)]));
  globalThis.getComputedStyle = (node) => ({
    display: "block",
    visibility: "visible",
    opacity: String(node.opacity),
  });
  return { querySelector: (selector) => nodes[selector] || null };
}

const canvas = {
  clientWidth: 1440,
  clientHeight: 900,
  getBoundingClientRect: () => ({ left: 0, top: 0, right: 1440, bottom: 900 }),
};

// After-slice critic finding 4: a faded subtitle keeps its text, so the deck measured as one box held a line nobody
// sees, and the free part's bottom moved with the length of the last line spoken.
test("the turn bar and the composer are measured on their own; a faded subtitle is not a page part", () => {
  const doc = pageOf({
    "#deck": { l: 220, t: 687, r: 1220, b: 884 },
    "#subtitle": { l: 240, t: 693, r: 1200, b: 724, opacity: 0 },
    "#turnbar": { l: 220, t: 728, r: 1220, b: 817 },
    "#composer": { l: 340, t: 827, r: 1100, b: 884 },
  });
  const boxes = pageBoxes(doc, canvas);
  assert.deepEqual(boxes, [
    { l: 220, t: 728, r: 1220, b: 817 },
    { l: 340, t: 827, r: 1100, b: 884 },
  ]);
});

const card = { l: 1052, t: 397, r: 1412, b: 431, hidden: true }; // the roll card at 1440x900, hidden

// The fight's camera keeps clear of the parts that will come: the hidden roll card is measured as if it showed.
test("a hidden roll card is measured for a fight's turn, and hidden again", () => {
  const doc = pageOf({ "#rollcard": card });
  assert.deepEqual(pageBoxes(doc, canvas), [{ l: 1052, t: 397, r: 1412, b: 431 }]);
  assert.equal(doc.querySelector("#rollcard").hidden, true);
});

// Review: a beat's figure was judged against the hidden roll card too (the right fifth to third of the screen counted
// as off screen, so the camera glided to a figure nothing covered), and its 40 px side margin was gone.
test("a beat's figure is judged against the parts that show, 40 px in from the canvas's sides", () => {
  const doc = pageOf({ "#rollcard": card });
  assert.deepEqual(pageBoxes(doc, canvas, { ahead: false }), []);
  assert.equal(doc.querySelector("#rollcard").shown, 0, "never unhidden");
  assert.deepEqual(beatArea(doc, canvas), { l: 40, t: 40, r: 1400, b: 860 });
  const shown = pageOf({ "#rollcard": { ...card, hidden: false } });
  assert.equal(beatArea(shown, canvas).r, 1052 - 10, "a roll card that shows is kept clear");
});

// Review: the hidden card was measured empty until the first roll (250 px wide) and full after it (up to 360), so the
// place a fight's start kept for it was smaller than the card that then came. One width, empty or full.
test("the roll card is as wide empty as it is with any roll on it", () => {
  const css = readFileSync(new URL("../../web/css/overlays.css", import.meta.url), "utf8");
  const rule = css.match(/#rollcard \{([^}]*)\}/)[1];
  assert.match(rule, /^\s*width: /m, "a width of its own");
  assert.doesNotMatch(rule, /min-width|max-width/, "no range for its words to move it in");
});
