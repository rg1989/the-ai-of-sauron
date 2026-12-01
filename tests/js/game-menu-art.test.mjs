// The game menu's art (docs/SPEC.md 5b; tools/cut_menu_art.py): every entry the menu can show has its emblem on
// disk and its rule in the stylesheet, and the frame the box wears is there: a missing picture is a failed test,
// never an empty button.
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import test from "node:test";

import { gameMenuEntries } from "../../web/js/ui/views.js";

const WEB = new URL("../../web/", import.meta.url);
const css = readFileSync(new URL("css/game-menu.css", WEB), "utf8");
const ids = gameMenuEntries({ host: true, muted: false, rest: true, play: true }).map((entry) => entry.id);

test("every entry of the game menu has its emblem and the rule that shows it", () => {
  assert.equal(ids.length, 9);
  for (const id of ids) {
    assert.ok(existsSync(new URL(`img/menu/${id}.png`, WEB)), `web/img/menu/${id}.png`);
    assert.ok(css.includes(`.mm[data-entry="${id}"]::after`), `a rule for ${id}`);
    assert.ok(css.includes(`url("/img/menu/${id}.png")`), `the picture of ${id}`);
  }
});

test("the menu's frame is on disk and the page loads its stylesheet", () => {
  assert.ok(existsSync(new URL("img/menu/frame.webp", WEB)));
  assert.ok(css.includes('url("/img/menu/frame.webp")'));
  assert.match(readFileSync(new URL("index.html", WEB), "utf8"), /href="\/css\/game-menu\.css"/);
});
