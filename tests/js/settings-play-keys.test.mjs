// The play screen's key handlers (web/js/play/controls.js) ask the key map (core/keymap.js): skip, hold to talk
// and End my turn follow a rebind; nothing fires while the player types in a field; End my turn presses the turn
// bar's End turn button only when the bar is there and it is my turn.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";

import { wireControls } from "../../web/js/play/controls.js";
import { rebind } from "../../web/js/core/keymap.js";
import { el, installDom } from "./fake-dom.mjs";
import { fakeStorage, fakeTarget, keyEvent, useStorage } from "./settings-fakes.mjs";

function wired({ speaking = false, boxEmpty = true } = {}) {
  installDom();
  const seen = [];
  const target = fakeTarget();
  const bar = el("div");
  bar.hidden = true;
  const end = el("button", "gold end");
  end.addEventListener("click", () => seen.push("end turn"));
  bar.append(end);
  wireControls({
    states: { latest: null },
    composer: { boxEmpty: () => boxEmpty, seat: () => 1 },
    mic: { start: () => seen.push("talk"), stop: () => seen.push("stop") },
    player: { skip: () => seen.push("skip") },
    timeline: { current: () => (speaking ? { kind: "line" } : null) },
    post: async () => ({ ok: true }),
    zoneExits: () => [],
    chosenAttack: () => null,
    target,
    turnbar: () => bar,
  });
  const press = (key, extra = {}) => target.fire("keydown", keyEvent(key, extra));
  const lift = (key) => target.fire("keyup", keyEvent(key));
  return { seen, press, lift, bar, end };
}

beforeEach(() => useStorage(fakeStorage()));

test("N skips and V held talks, out of the box", () => {
  const { seen, press, lift } = wired();
  press("n");
  press("v");
  lift("v");
  assert.deepEqual(seen, ["skip", "talk", "stop"]);
});

test("skip and talk follow a rebind; the old keys do nothing", () => {
  rebind("skip", "k");
  rebind("talk", "t");
  const { seen, press, lift } = wired();
  press("n");
  press("v");
  lift("v");
  assert.deepEqual(seen, []);
  press("k");
  press("t");
  lift("t");
  assert.deepEqual(seen, ["skip", "talk", "stop"]);
});

test("typing in a field fires nothing", () => {
  rebind("endTurn", "x");
  const { seen, press, bar } = wired({ boxEmpty: false });
  bar.hidden = false;
  bar.className = "mine";
  const field = el("input");
  for (const key of ["n", "v", "x", "w"]) press(key, { target: field });
  assert.deepEqual(seen, []);
});

test("End my turn presses End turn only when the bar is there and the turn is mine", () => {
  rebind("endTurn", "x");
  const { seen, press, bar, end } = wired();
  press("x");
  assert.deepEqual(seen, [], "no fight: no bar");
  bar.hidden = false;
  bar.className = "theirs";
  end.hidden = true;
  press("x");
  assert.deepEqual(seen, [], "another's turn");
  bar.className = "mine";
  end.hidden = false;
  press("x");
  assert.deepEqual(seen, ["end turn"]);
});

test("End my turn has no key at first: no letter presses End turn", () => {
  const { seen, press, bar } = wired();
  bar.hidden = false;
  bar.className = "mine";
  for (const key of ["x", "e", "enter", " "]) press(key);
  assert.deepEqual(seen, []);
});

test("a letter typed in another field while a line is spoken is typed, not a skip", () => {
  const { seen, press } = wired({ speaking: true, boxEmpty: true });
  let prevented = false;
  press("n", { target: el("input"), preventDefault: () => (prevented = true) });
  assert.equal(prevented, false, "the n is typed");
  assert.deepEqual(seen, [], "the line goes on");
});

test("in the empty text box N still skips the line being spoken", () => {
  const { seen, press } = wired({ speaking: true, boxEmpty: true });
  const draft = el("textarea");
  draft.id = "draft";
  press("n", { target: draft });
  assert.deepEqual(seen, ["skip"]);
});

test("window blur releases held push-to-talk (V)", () => {
  const { seen, press } = wired();
  const target = fakeTarget();
  const local = [];
  wireControls({
    states: { latest: null },
    composer: { boxEmpty: () => true, seat: () => 1 },
    mic: { start: () => local.push("talk"), stop: () => local.push("stop") },
    player: { skip: () => {} },
    timeline: { current: () => null },
    post: async () => ({ ok: true }),
    zoneExits: () => [],
    chosenAttack: () => null,
    target,
    turnbar: () => null,
  });
  void seen;
  void press;
  target.fire("keydown", keyEvent("v"));
  target.fire("blur", {});
  assert.deepEqual(local, ["talk", "stop"]);
});

test("play keys ignore V/N/Z/endTurn when view !== play, in SELECT/contentEditable, or when a modal is open", () => {
  rebind("endTurn", "x");
  const { seen, press, bar, end } = wired({ speaking: true, boxEmpty: true });
  bar.hidden = false;
  bar.className = "mine";
  end.hidden = false;
  const sneak = el("button", "tile sneak");
  sneak.addEventListener("click", () => seen.push("sneak"));
  bar.append(sneak);

  const modals = new Map();
  for (const id of ["levelUp", "confirm", "watchGate", "gamemenu", "settings", "heroWindow"]) {
    const node = el("div");
    node.hidden = true;
    modals.set(id, node);
  }
  document.getElementById = (id) => modals.get(id) || null;
  document.body.dataset.view = "lobby";
  for (const key of ["v", "n", "z", "x"]) press(key);
  assert.deepEqual(seen, [], "blocked when view !== play");

  document.body.dataset.view = "play";
  const select = el("select");
  const editable = el("div");
  editable.isContentEditable = true;
  for (const key of ["v", "n", "z", "x"]) {
    press(key, { target: select });
    press(key, { target: editable });
  }
  assert.deepEqual(seen, [], "blocked in SELECT and contentEditable");

  for (const [id, node] of modals) {
    node.hidden = false;
    for (const key of ["v", "n", "z", "x"]) press(key);
    node.hidden = true;
    assert.deepEqual(seen, [], `blocked while #${id} is open`);
  }

  press("z");
  assert.deepEqual(seen, ["sneak"], "works once in play with no modals open");
});
