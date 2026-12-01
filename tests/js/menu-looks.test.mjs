// The menu screens' looks that a playtest found wrong, held by their CSS (docs/SPEC.md 5b; docs/notes/
// play-screen.md "Seen on screen"): the board's name plates never show over the title or a menu screen, the
// backdrop stands under the lobby and the menus, the settings panel stands in the middle of a menu screen, the
// story card is wide enough for "Play this story" to show without scrolling, and the menu screens' scroll bars
// are the game's own.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const css = (name) => readFileSync(new URL(`../../web/css/${name}`, import.meta.url), "utf8");
const labels = readFileSync(new URL("../../web/js/board/figures/labels.js", import.meta.url), "utf8");

function rule(text, selector) {
  const at = text.indexOf(`${selector} {`);
  assert.ok(at >= 0, `the stylesheet has ${selector}`);
  return text.slice(at, text.indexOf("}", at));
}

function zIndex(block) {
  const found = block.match(/z-index:\s*(\d+)/);
  assert.ok(found, "a z-index");
  return Number(found[1]);
}

test("the board's name plates are hidden on every screen but play (they showed over the title)", () => {
  assert.match(css("base.css"), /body:not\(\[data-view="play"\]\) \.fig-layer \{\s*visibility: hidden;/);
  const plates = Number(labels.match(/\.fig-layer \{[^}]*z-index: (\d+)/)[1]);
  const backdrop = zIndex(rule(css("title.css"), "#menubg"));
  assert.ok(backdrop > plates, "the backdrop covers the plate layer");
  assert.ok(backdrop < zIndex(rule(css("lobby.css"), "#lobby")), "the lobby stands over the backdrop");
});

test("over a menu screen the settings panel stands in the middle, also from top to bottom", () => {
  const block = rule(css("settings.css"), 'body[data-view="lobby"] #settings');
  assert.match(block, /left: 50%/);
  // not at the top edge: its top is where the tallest tab stands in the middle (settings-looks.test.mjs)
  assert.match(block, /top: max\(var\(--gutter\), calc\(50vh - /);
});

// Owner, 2026-11-22: "smaller, nicer, minimal, so we could have many more": a grid of small cards, the long words
// folded away; a short card keeps Play this story in sight at 1440x900 and 1024x768.
test("the stories are a grid of small cards, each cover a short 16:10 picture", () => {
  assert.match(css("menus.css"), /grid-template-columns: repeat\(auto-fill, minmax\(260px, 1fr\)\)/);
  assert.match(rule(css("menus.css"), ".story-card .cover"), /aspect-ratio: 16 \/ 10/);
});

test("the menus and the lobby scroll with the game's own dark and gold scroll bar", () => {
  assert.match(rule(css("menus.css"), "#menus"), /scrollbar-color:/);
  assert.match(rule(css("lobby.css"), "#lobby"), /scrollbar-color:/);
});

test("the lobby's footer reaches both edges of the window (over the backdrop it was a band with a gap each side)", () => {
  const foot = rule(css("lobby.css"), ".lobby-foot");
  assert.match(foot, /width: calc\(100% \+ 2 \* var\(--gutter\)\)/);
  assert.match(foot, /margin: auto calc\(-1 \* var\(--gutter\)\) 0/);
  assert.match(foot, /border-top: 1px solid var\(--line\)/, "a clear edge: no card's name half under it");
  assert.doesNotMatch(foot, /rgba\(11, 9, 8, 0\)/, "no see-through band at its top");
});
