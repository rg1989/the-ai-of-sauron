// The DM's style sliders (web/js/ui/dm-style.js, docs/notes/dm-style.md; owner, 2026-11-23): one row a slider from
// the snapshot's `style` block, its name, a range of its steps and the chosen step's name; the host's letting go
// sends the style command; a guest's ranges are locked; a state that comes mid-drag never jumps the knob held.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";

import { installDom, el } from "./fake-dom.mjs";
import { makeDmStyle } from "../../web/js/ui/dm-style.js";

const STEPS = ["None", "Light", "Real", "Graphic", "Brutal"];
const block = (gore = 1, adultTop = 2) => ({
  sliders: [
    { id: "adult", name: "Adult content", level: 1, top: adultTop, steps: ["None", "Flirting", "Romance"] },
    { id: "gore", name: "Gore", level: gore, top: 4, steps: STEPS },
  ],
});
const stateOf = (style, host = "host") => ({ phase: "lobby", host, style });

let posted;
let refused;
let answer;

beforeEach(() => {
  installDom();
  posted = [];
  refused = [];
  answer = { ok: true };
});

async function post(route, body) {
  posted.push([route, body]);
  return answer;
}

function styleFor(meId) {
  const root = el("div");
  const sliders = makeDmStyle({ root, post, meId: () => meId, onRefuse: (text) => refused.push(text) });
  return { root, sliders };
}

const inputs = (root) => root.all().filter((node) => node.tagName === "INPUT");
const steps = (root) => root.all().filter((node) => node.classList.contains("step"));
const tick = () => new Promise((resolve) => setTimeout(resolve, 0));

test("the host gets a range a slider, at its step, with the step's name", () => {
  const { root, sliders } = styleFor("host");
  sliders.render(stateOf(block()));
  const [adult, gore] = inputs(root);
  assert.equal(root.hidden, false);
  assert.deepEqual([adult.attributes.max, gore.attributes.max], ["2", "4"]);
  assert.equal(gore.value, "1");
  assert.equal(gore.disabled, false);
  assert.deepEqual(
    steps(root).map((n) => n.textContent),
    ["Flirting", "Light"],
  );
});

test("dragging names the step at once and letting go sends the style command", async () => {
  const { root, sliders } = styleFor("host");
  sliders.render(stateOf(block()));
  const gore = inputs(root)[1];
  gore.value = "3";
  gore.dispatch("input");
  assert.equal(steps(root)[1].textContent, "Graphic");
  sliders.render(stateOf(block(1))); // a state from before the drag ends: the knob held stays
  assert.equal(gore.value, "3");
  gore.dispatch("change");
  await tick();
  assert.deepEqual(posted, [["style", { slider: "gore", level: 3 }]]);
  sliders.render(stateOf(block(3)));
  assert.equal(gore.value, "3");
});

test("a refusal is said and the next state puts the knob back", async () => {
  answer = { ok: false, error: "Only the host can do that." };
  const { root, sliders } = styleFor("host");
  sliders.render(stateOf(block()));
  const gore = inputs(root)[1];
  gore.value = "4";
  gore.dispatch("change");
  await tick();
  assert.deepEqual(refused, ["Only the host can do that."]);
  sliders.render(stateOf(block(1)));
  assert.equal(gore.value, "1");
  assert.equal(steps(root)[1].textContent, "Light");
});

test("a guest sees the same sliders, locked", () => {
  const { root, sliders } = styleFor("c-1");
  sliders.render(stateOf(block(2)));
  assert.ok(inputs(root).every((input) => input.disabled));
  assert.equal(steps(root)[1].textContent, "Real");
});

test("no style block (the menu) hides the sliders", () => {
  const { root, sliders } = styleFor("host");
  sliders.render({ phase: "menu", style: null });
  assert.equal(root.hidden, true);
});
