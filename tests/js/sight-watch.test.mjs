// What a figure watches, on the page (docs/sight-and-sneak.md section 5): Shift held with the pointer over a
// non-hero figure lights the squares of its watch, as the server answers GET /api/watch?id=<figure>; asked once
// per figure and snapshot version; letting go of Shift or leaving the figure takes it away. The page never
// computes a shape.
import { test } from "node:test";
import assert from "node:assert/strict";
import { makeSightWatch, watchUrl, watchable, wireSightKeys } from "../../web/js/ui/sight-watch.js";

const NIB = { kind: "figure", id: "nib", name: "Nib" };
const ROMAN = { kind: "figure", id: "roman", name: "Roman" };
const WATCH = { id: "nib", facing: 180, cone: 180, sight: 4, speed: 6, sees: [[1, 2]], sneak: [], walks: [] };

function snapshot(v = 7) {
  return {
    v,
    figures: [
      { id: "roman", side: "hero" },
      { id: "nib", side: "foe" },
      { id: "folio", side: "friend" },
    ],
  };
}

// A fake server: every ask is kept; each answer waits until the test lets it go.
function setup({ answer = WATCH } = {}) {
  const asked = [];
  const shown = [];
  let state = snapshot();
  const waiting = [];
  const get = (url) =>
    new Promise((done) => {
      asked.push(url);
      waiting.push(() => done(typeof answer === "function" ? answer(url) : answer));
    });
  const watch = makeSightWatch({ get, show: (w) => shown.push(w), latest: () => state });
  const answerAll = async () => {
    while (waiting.length) waiting.shift()();
    await new Promise((done) => setTimeout(done, 0));
  };
  return { watch, asked, shown, answerAll, setState: (s) => (state = s) };
}

test("the url names the figure", () => {
  assert.equal(watchUrl("kobold 1"), "/api/watch?id=kobold%201");
});

test("only a figure that is not a hero has a watch", () => {
  const state = snapshot();
  assert.equal(watchable(NIB, state), true);
  assert.equal(watchable({ kind: "figure", id: "folio" }, state), true);
  assert.equal(watchable(ROMAN, state), false);
  assert.equal(watchable({ kind: "ground", cell: [1, 1] }, state), false);
  assert.equal(watchable(null, state), false);
  assert.equal(watchable({ kind: "figure", id: "ghost" }, state), false);
});

test("Shift over a foe asks once and lights its watch", async () => {
  const { watch, asked, shown, answerAll } = setup();
  assert.equal(watch.point(NIB), NIB, "point hands the found thing back");
  assert.deepEqual(asked, [], "no Shift: nothing asked");
  watch.shift(true);
  assert.deepEqual(asked, ["/api/watch?id=nib"]);
  await answerAll();
  assert.deepEqual(shown.at(-1), WATCH);
  watch.point(NIB);
  watch.shift(true);
  assert.equal(asked.length, 1, "the same figure and version is not asked again");
});

test("the pointer arriving on a foe while Shift is held asks too", async () => {
  const { watch, asked, shown, answerAll } = setup();
  watch.shift(true);
  watch.point({ kind: "ground", cell: [3, 3] });
  assert.deepEqual(asked, []);
  watch.point(NIB);
  assert.equal(asked.length, 1);
  await answerAll();
  assert.deepEqual(shown.at(-1), WATCH);
});

test("letting go of Shift, or leaving the figure, takes the watch away", async () => {
  const { watch, shown, answerAll } = setup();
  watch.point(NIB);
  watch.shift(true);
  await answerAll();
  watch.shift(false);
  assert.equal(shown.at(-1), null);
  watch.shift(true);
  assert.deepEqual(shown.at(-1), WATCH, "kept: shown again at once");
  watch.point(null);
  assert.equal(shown.at(-1), null);
  watch.point(ROMAN);
  assert.equal(shown.at(-1), null);
});

test("a new snapshot version asks again", async () => {
  const { watch, asked, answerAll, setState } = setup();
  watch.point(NIB);
  watch.shift(true);
  await answerAll();
  setState(snapshot(8));
  watch.refresh();
  assert.equal(asked.length, 2);
});

test("an answer that comes after Shift was let go is not shown", async () => {
  const { watch, shown, answerAll } = setup();
  watch.point(NIB);
  watch.shift(true);
  watch.shift(false);
  await answerAll();
  assert.ok(shown.every((w) => w === null));
});

test("a refusal (not in sight) shows nothing and is not asked again for that version", async () => {
  const { watch, asked, shown, answerAll } = setup({ answer: null });
  watch.point(NIB);
  watch.shift(true);
  await answerAll();
  assert.ok(shown.every((w) => w === null));
  watch.shift(false);
  watch.shift(true);
  assert.equal(asked.length, 1);
});

test("the same press does not show the same watch again and again", async () => {
  const { watch, shown, answerAll } = setup();
  watch.point(NIB);
  watch.shift(true);
  await answerAll();
  const count = shown.length;
  watch.point(NIB);
  watch.point(NIB);
  watch.shift(true);
  assert.equal(shown.length, count);
});

// A window that only keeps its listeners.
function fakeWindow() {
  const heard = {};
  return {
    addEventListener: (type, fn) => (heard[type] = fn),
    fire: (type, event = {}) => heard[type]({ target: null, ...event }),
  };
}

test("the Shift key held and let go; leaving the window lets go; Shift typed in a field is a capital letter", () => {
  const presses = [];
  const target = fakeWindow();
  wireSightKeys(target, { shift: (down) => presses.push(down) });
  target.fire("keydown", { key: "Shift" });
  target.fire("keydown", { key: "a" });
  target.fire("keyup", { key: "Shift" });
  target.fire("keydown", { key: "Shift", target: { tagName: "TEXTAREA" } });
  target.fire("keydown", { key: "Shift" });
  target.fire("blur");
  assert.deepEqual(presses, [true, false, true, false]);
});

test("it tells whether Shift is held", () => {
  const { watch } = setup();
  assert.equal(watch.held(), false);
  watch.shift(true);
  assert.equal(watch.held(), true);
  watch.shift(false);
  assert.equal(watch.held(), false);
});
