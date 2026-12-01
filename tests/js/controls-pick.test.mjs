// A left click on the board while an entry of the panel is chosen (web/js/play/controls.js, docs/action-panel.md
// section 5.1): on a figure it may be used on it is used, and one use lets go of it once the server took it; a
// refusal keeps it chosen; anywhere else nothing is sent, only a soft toast says how to go on.
import { test } from "node:test";
import assert from "node:assert/strict";
import { fakeTarget } from "./settings-fakes.mjs";
import { wireControls } from "../../web/js/play/controls.js";

const state = {
  phase: "play",
  seats: [{ id: 1, hero: "roman", played_by: "host" }],
  figures: [
    { id: "roman", name: "Roman", side: "hero", cell: [8, 10] },
    { id: "nib", name: "Nib", side: "foe", cell: [9, 11] },
  ],
  fight: null,
};
const fireBolt = { id: "fire-bolt", group: "cantrip", aim: "foe", spent: false };

function wired(answer = { ok: true }) {
  const seen = { posted: [], toasts: [], letGo: 0, words: [], choose: (item) => (chosen = item) };
  let chosen = fireBolt;
  const controls = wireControls({
    states: { latest: state },
    composer: { boxEmpty: () => true, seat: () => 1, startWords: (text) => seen.words.push(text) },
    mic: { start: () => {}, stop: () => {} },
    player: { skip: () => {} },
    timeline: { current: () => null },
    post: async (route, body) => {
      seen.posted.push([route, body]);
      return typeof answer === "function" ? answer() : answer;
    },
    zoneExits: () => [],
    chosenAttack: () => chosen,
    letGo: () => {
      seen.letGo += 1;
      chosen = null;
    },
    toast: (text, options) => seen.toasts.push([text, options]),
    target: fakeTarget(),
    turnbar: () => null,
  });
  return { controls, seen };
}

test("a click on a foe with a spell chosen casts it, and that one use lets go of the choice", async () => {
  const { controls, seen } = wired();
  await controls.onPick({ cell: [9, 11], figure: "nib", item: null, x: 300, y: 200 });
  assert.deepEqual(seen.posted, [["attack", { seat: 1, target: "nib", attack: "fire-bolt" }]]);
  assert.equal(seen.letGo, 1);
  assert.deepEqual(seen.toasts, []);
});

test("a refused use keeps the entry chosen and says why at the pointer", async () => {
  const { controls, seen } = wired({ ok: false, error: "Nib is out of range." });
  await controls.onPick({ cell: [9, 11], figure: "nib", item: null, x: 300, y: 200 });
  assert.equal(seen.letGo, 0);
  assert.deepEqual(seen.toasts, [["Nib is out of range.", { at: { x: 300, y: 200 } }]]);
});

test("a click on bare ground with an entry chosen walks nowhere: a soft toast only", async () => {
  const { controls, seen } = wired();
  await controls.onPick({ cell: [5, 6], figure: null, item: null, x: 300, y: 200 });
  assert.deepEqual(seen.posted, []);
  assert.equal(seen.letGo, 0);
  assert.deepEqual(seen.toasts, [
    ["Choose a target, or right-click to let go.", { at: { x: 300, y: 200 }, calm: true }],
  ]);
});

// Review finding 6: the answer comes late; meanwhile the player chose another entry, or clicked the foe again.
function later() {
  let answer;
  const posted = new Promise((resolve) => (answer = resolve));
  return { posted, answer };
}

test("a late answer lets go only of the entry it used, never of one chosen meanwhile", async () => {
  const wait = later();
  const { controls, seen } = wired(() => wait.posted);
  const click = controls.onPick({ cell: [9, 11], figure: "nib", item: null, x: 300, y: 200 });
  const missile = { id: "magic-missile", group: "spell", aim: "foe", spent: false };
  seen.choose(missile); // the next spell is chosen while the answer is on its way
  wait.answer({ ok: true });
  await click;
  assert.equal(seen.letGo, 0);
});

test("a second click while a use is on its way sends nothing again", async () => {
  const wait = later();
  const { controls, seen } = wired(() => wait.posted);
  const first = controls.onPick({ cell: [9, 11], figure: "nib", item: null, x: 300, y: 200 });
  const second = controls.onPick({ cell: [9, 11], figure: "nib", item: null, x: 300, y: 200 });
  wait.answer({ ok: true });
  await Promise.all([first, second]);
  assert.equal(seen.posted.length, 1);
  assert.equal(seen.letGo, 1);
  await controls.onPick({ cell: [9, 11], figure: "nib", item: null, x: 300, y: 200 }); // nothing chosen now
  assert.equal(seen.posted.length, 2, "once the answer came, a click acts again (the default blow)");
});

test("onEndTurn returns whether the POST succeeded", async () => {
  const okControls = wired({ ok: true }).controls;
  assert.equal(await okControls.onEndTurn(1), true);
  const bad = wired({ ok: false, error: "Not your turn." });
  assert.equal(await bad.controls.onEndTurn(1), false);
  assert.deepEqual(bad.seen.toasts, [["Not your turn.", undefined]]);
});

test("onUse guards against concurrent self-cast double-submits", async () => {
  const wait = later();
  const { controls, seen } = wired(() => wait.posted);
  const selfBuff = { id: "second-wind", group: "ability", aim: "self" };
  const first = controls.onUse(1, selfBuff);
  const second = controls.onUse(1, selfBuff);
  wait.answer({ ok: true });
  await Promise.all([first, second]);
  assert.equal(seen.posted.length, 1);
  assert.deepEqual(seen.posted[0], ["attack", { seat: 1, attack: "second-wind", target: "roman" }]);
});
