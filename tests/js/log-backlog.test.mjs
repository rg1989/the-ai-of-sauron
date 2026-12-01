// The backlog (web/js/ui/log.js `peek`; owner, 2026-11-23): the lines already gone, shown faint above the composer
// on hover, are the story log's lines: each once, in order, cleared with it.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

import { installDom, el } from "./fake-dom.mjs";
import { makeLog } from "../../web/js/ui/log.js";

function setup() {
  installDom();
  const drawer = el("aside");
  const list = el("ol");
  drawer.append(list);
  const peek = el("ol");
  const log = makeLog({ list, button: el("button"), close: el("button"), peek });
  return { list, peek, log };
}

test("the backlog gets every played line once, as the story log does", () => {
  const { list, peek, log } = setup();
  log.add(
    { seq: 1, by: "luca", name: "Captain Luca Brandt", text: "Get indoors before the bell." },
    "figure",
  );
  log.add({ seq: 2, by: "narrator", text: "A bell tolls once." }, "narrator");
  log.add({ seq: 2, by: "narrator", text: "A bell tolls once." }, "narrator");
  assert.equal(peek.children.length, 2);
  assert.equal(peek.children.length, list.children.length);
  assert.equal(peek.children[0].textContent, "Captain Luca BrandtGet indoors before the bell.");
  assert.equal(peek.children[1].classList.contains("narrator"), true);
});

test("filling the log on connect fills the backlog afresh", () => {
  const { peek, log } = setup();
  log.add({ seq: 9, by: "narrator", text: "Old line." }, "narrator");
  log.fill([{ seq: 1, by: "roman", name: "Roman", text: "Hello." }], () => "player");
  assert.equal(peek.children.length, 1);
  assert.equal(peek.children[0].textContent, "RomanHello.");
});

// How it looks (css/deck.css; owner, 2026-12-01: "it should not block the rest of the screen", and the Skip button
// "tends to disappear" under the pointer).
function rule(selector) {
  const css = readFileSync(new URL("../../web/css/deck.css", import.meta.url), "utf8");
  const at = css.indexOf(`\n${selector} {`);
  assert.ok(at >= 0, `deck.css has ${selector}`);
  return css.slice(at, css.indexOf("}", at));
}

test("under the pointer the backlog keeps the size of the words' box and scrolls there", () => {
  assert.match(rule("#backlog"), /top: 0;/);
  assert.match(rule("#backlog"), /overflow-y: auto;/);
  assert.doesNotMatch(rule("#backlog"), /height:/);
  assert.doesNotMatch(rule("#backlog:hover"), /height|top|vh/, "it never grows over the board");
});

test("the backlog ends above the Skip button, which stays shown while the live words step aside", () => {
  assert.match(rule("#backlog"), /bottom: var\(--skip-room\);/);
  assert.match(rule("#backlog:hover ~ #subtitle"), /visibility: hidden;/);
  assert.match(rule("#backlog:hover ~ #subtitle #skipAll"), /visibility: visible;/);
});
