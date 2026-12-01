// Where the name label goes (web/js/ui/hover-label.js placeTip): beside the pointer, never off the window.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

import { installDom, el } from "./fake-dom.mjs";
import { makeHoverLabel, placeTip, stillLabel } from "../../web/js/ui/hover-label.js";

const box = { w: 1000, h: 700 };
const size = { w: 160, h: 40 };

test("the label sits right of and above the pointer, off the figure's plate at its feet (play-1)", () => {
  assert.deepEqual(placeTip({ x: 100, y: 100 }, size, box), { x: 124, y: 100 - 20 - 40 });
});

test("near the top it goes below the pointer", () => {
  assert.equal(placeTip({ x: 100, y: 30 }, size, box).y, 30 + 20);
});

test("near the right edge it stays inside the window", () => {
  assert.equal(placeTip({ x: 990, y: 100 }, size, box).x, 1000 - 160 - 8);
});

test("near the bottom it stays above the pointer", () => {
  assert.equal(placeTip({ x: 100, y: 680 }, size, box).y, 680 - 20 - 40);
});

// play-2 finding 13: the label 'The old well' covered the subtitle's words ("Gorp's ladle cracks R... the shin").
const subtitle = { x: 200, y: 560, w: 600, h: 60 };

test("a label that would cover the subtitle's words goes to the other side of the pointer", () => {
  const spot = placeTip({ x: 300, y: 640 }, size, box, [subtitle]);
  assert.ok(spot.y + size.h <= subtitle.y || spot.y >= subtitle.y + subtitle.h);
});

test("a label with no room off the subtitle is not shown", () => {
  const tall = { x: 0, y: 0, w: 1000, h: 700 };
  assert.equal(placeTip({ x: 300, y: 300 }, size, box, [tall]), null);
});

test("the label names only what the pointer was moved onto: a thing slid under a still pointer gets none", () => {
  assert.equal(stillLabel("figure:nib", "figure:nib"), true);
  assert.equal(stillLabel("figure:nib", "exit:J26"), false);
  assert.equal(stillLabel(null, "exit:J26"), false);
});

test("#hoverTip z-index sits below heroWindow (16), watchGate (17) and gamemenu/settings (18)", () => {
  const css = readFileSync(new URL("../../web/css/hover.css", import.meta.url), "utf8");
  const match = css.match(/#hoverTip\s*\{[\s\S]*?z-index:\s*(\d+)/);
  assert.ok(match);
  assert.equal(Number(match[1]), 14);
});

test("makeHoverLabel clears and skips lookup when view !== play or a modal is open", () => {
  const doc = installDom();
  doc.querySelectorAll = () => [];
  const modal = el("div");
  modal.id = "gamemenu";
  modal.hidden = true;
  doc.getElementById = (id) => (id === "gamemenu" ? modal : null);
  doc.body.dataset.view = "play";
  const savedRaf = globalThis.requestAnimationFrame;
  const savedW = globalThis.innerWidth;
  const savedH = globalThis.innerHeight;
  globalThis.requestAnimationFrame = (fn) => fn();
  globalThis.innerWidth = 1000;
  globalThis.innerHeight = 700;

  const canvas = el("canvas");
  canvas.getBoundingClientRect = () => ({ left: 0, top: 0 });
  const tip = el("div");
  tip.offsetWidth = 100;
  tip.offsetHeight = 30;
  tip.append(el("b", "name"), el("span", "hint"));
  const foundCalls = [];
  const label = makeHoverLabel(canvas, {
    tip,
    find: (px, py) => {
      foundCalls.push([px, py]);
      return px === null ? null : { kind: "figure", id: "nib" };
    },
    text: (found) => (found ? { name: "Nib", hint: "Talk" } : null),
  });
  try {
    canvas.dispatch("pointermove", { clientX: 50, clientY: 50, buttons: 0 });
    assert.equal(tip.hidden, false);
    // Opening a modal clears hover on refresh
    modal.hidden = false;
    label.refresh();
    assert.equal(tip.hidden, true);
    assert.deepEqual(foundCalls.at(-1), [null, undefined]);
    // Leaving play view clears hover and skips lookup
    modal.hidden = true;
    doc.body.dataset.view = "lobby";
    const before = foundCalls.length;
    canvas.dispatch("pointermove", { clientX: 60, clientY: 60, buttons: 0 });
    assert.equal(tip.hidden, true);
    assert.ok(foundCalls.slice(before).every(([px]) => px === null));
  } finally {
    label.dispose();
    globalThis.requestAnimationFrame = savedRaf;
    globalThis.innerWidth = savedW;
    globalThis.innerHeight = savedH;
  }
});
