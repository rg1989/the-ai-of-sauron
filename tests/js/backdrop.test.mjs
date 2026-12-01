// The menu backdrop, wired (web/js/ui/backdrop.js, docs/SPEC.md 5b): each view the page shows sets the picture,
// the embers and the title music: on the menu screens and the party screen all three; in play none (the music fades
// out); the embers stop while the tab is hidden; the first click or key lets the music start.
import { test } from "node:test";
import assert from "node:assert/strict";

import { makeBackdrop } from "../../web/js/ui/backdrop.js";
import { fakeTarget } from "./settings-fakes.mjs";

function parts() {
  const calls = [];
  const doc = fakeTarget();
  doc.hidden = false;
  const target = fakeTarget();
  const backdrop = makeBackdrop({
    art: { show: (view) => calls.push(["art", view]) },
    embers: { run: (on) => calls.push(["embers", on]) },
    music: { want: (on) => calls.push(["music", on]), unlock: () => calls.push(["unlock"]) },
    doc,
    target,
  });
  return { calls, doc, target, backdrop };
}

test("a menu screen shows the picture, runs the embers and wants the music", () => {
  for (const view of ["title", "stories", "name", "waiting", "lobby"]) {
    const { calls, backdrop } = parts();
    backdrop.show(view);
    assert.deepEqual(calls, [
      ["art", view],
      ["embers", true],
      ["music", true],
    ]);
  }
});

test("in play the embers stop and the music goes; the boot screen leaves the music alone", () => {
  const { calls, backdrop } = parts();
  backdrop.show("play");
  assert.deepEqual(calls, [
    ["art", "play"],
    ["embers", false],
    ["music", false],
  ]);
  calls.length = 0;
  backdrop.show("boot");
  assert.deepEqual(calls, [
    ["art", "boot"],
    ["embers", false],
  ]);
});

test("a hidden tab stops the embers; shown again on a menu screen they run", () => {
  const { calls, doc, backdrop } = parts();
  backdrop.show("title");
  calls.length = 0;
  doc.hidden = true;
  doc.fire("visibilitychange", {});
  assert.deepEqual(calls, [["embers", false]]);
  doc.hidden = false;
  doc.fire("visibilitychange", {});
  assert.deepEqual(calls.at(-1), ["embers", true]);
  backdrop.show("play");
  calls.length = 0;
  doc.fire("visibilitychange", {});
  assert.deepEqual(calls, [["embers", false]]);
});

test("a click or a key lets the music start (a browser plays nothing before one)", () => {
  const { calls, target } = parts();
  target.fire("pointerdown", {});
  target.fire("keydown", { key: "a" });
  assert.deepEqual(calls, [["unlock"], ["unlock"]]);
});
