// The top right buttons (docs/action-panel.md section 5.4): the story so far, the sound and the menu keep their ids
// and words, each names a game-icons.net glyph that is on disk (a missing one fails here, never silently on
// screen), and the page puts that glyph on the button through a CSS mask.
import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { installDom, el } from "./fake-dom.mjs";
import { UI_ICONS } from "../../web/js/ui/icon-names.js";
import { paintCorner } from "../../web/js/ui/hud.js";

const root = (path) => fileURLToPath(new URL(`../../${path}`, import.meta.url));
const page = readFileSync(root("web/index.html"), "utf8");
const corner = page.slice(page.indexOf('<div id="corner">'), page.indexOf('<aside id="log"'));
const buttons = [...corner.matchAll(/<button\s([^>]*)>/g)].map((m) => m[1]);
const attr = (button, name) => (new RegExp(`${name}="([^"]*)"`).exec(button) || [])[1];

test("the three corner buttons keep their ids and words, each with its own glyph on disk", () => {
  const seen = buttons.map((b) => [
    attr(b, "id"),
    attr(b, "aria-label"),
    attr(b, "data-tip"),
    attr(b, "data-icon"),
  ]);
  assert.deepEqual(seen, [
    ["logBtn", "The story so far", "The story so far", "story"],
    ["muteBtn", "Sound", "Sound", "sound"],
    ["menuBtn", "Menu", "Menu (Esc)", "menu"],
  ]);
  const names = seen.map(([, , , icon]) => UI_ICONS[icon]);
  assert.equal(new Set(names).size, 3);
  for (const name of names) assert.ok(existsSync(root(`web/icons/gi/${name}.svg`)), `${name}.svg is missing`);
  assert.match(corner, /class="strike"/, "the sound button has its stroke for off");
});

test("paintCorner masks each button's glyph with its icon file", () => {
  installDom();
  const box = el();
  for (const icon of ["story", "sound", "menu"]) {
    const button = el("button");
    button.dataset.icon = icon;
    button.append(el("i", "cglyph"));
    box.append(button);
  }
  paintCorner(box);
  const masks = box.querySelectorAll(".cglyph").map((g) => g.style["--icon"]);
  assert.deepEqual(masks, [
    'url("/icons/gi/scroll-quill.svg")',
    'url("/icons/gi/lyre.svg")',
    'url("/icons/gi/visored-helm.svg")',
  ]);
});
