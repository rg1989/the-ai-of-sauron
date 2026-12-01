// Subtitle linger timer (web/js/ui/subtitles.js): pauses with the play clock and clears on dispose/clear.
import assert from "node:assert/strict";
import test from "node:test";

import { installDom, el } from "./fake-dom.mjs";
import { fakeClock } from "./fake-clock.mjs";
import { makeSubtitles } from "../../web/js/ui/subtitles.js";

function setup() {
  installDom();
  const root = el("div");
  root.append(el("div", "who"), el("div", "text"));
  const { clock, time } = fakeClock();
  const subtitles = makeSubtitles(root, { clock });
  return { root, clock, time, subtitles };
}

test("subtitle linger pauses while the play clock is held and fades only after release", () => {
  const { root, clock, time, subtitles } = setup();
  const beat = { seq: 1, by: "nib", name: "Nib", text: "Hold fast!" };
  subtitles.show(beat, "figure");
  assert.equal(root.classList.contains("on"), true);
  subtitles.done(beat);
  time.advance(300);
  clock.hold();
  time.advance(60000);
  assert.equal(root.classList.contains("on"), true, "linger must not expire while paused");
  clock.release();
  time.advance(399);
  assert.equal(root.classList.contains("on"), true);
  time.advance(1);
  assert.equal(root.classList.contains("on"), false);
});

test("dispose cancels any pending subtitle linger timer", () => {
  const { root, time, subtitles } = setup();
  const beat = { seq: 2, by: "nib", name: "Nib", text: "Wait!" };
  subtitles.show(beat, "figure");
  subtitles.done(beat);
  subtitles.dispose();
  assert.equal(root.classList.contains("on"), false);
  // Showing a new beat with the same seq later must not be faded early by the disposed timer
  subtitles.show(beat, "figure");
  time.advance(1000);
  assert.equal(root.classList.contains("on"), true);
});

// Owner, 2026-11-22: "the old text fades away as the new lines appear, it scrolls ... so we would not have such large
// walls of text". A line shows a sentence at a time, each when the voice gets to it (its share of the line's time);
// the box keeps the newest at the bottom and the old rise and fade (css/deck.css).
test("a line comes a sentence at a time, each when the voice reaches it", () => {
  installDom();
  const root = el("div");
  root.append(el("div", "who"), el("div", "text"));
  const { clock, time } = fakeClock();
  const subtitles = makeSubtitles(root, { clock, speed: () => 1 });
  const text = root.querySelector(".text");
  subtitles.show(
    { seq: 3, by: "narrator", text: "The bell rings once. The shutters close.", ms: 4000 },
    "narrator",
  );
  assert.deepEqual(
    text.children.map((c) => c.textContent),
    ["The bell rings once."],
  );
  time.advance(2040); // the first sentence is 20 of the 39 letters: the second comes at 4000 * 20 / 39
  assert.equal(text.children.length, 1);
  time.advance(20);
  assert.deepEqual(
    text.children.map((c) => c.textContent),
    ["The bell rings once.", "The shutters close."],
  );
});

test("a new line cancels the sentences still to come of the last", () => {
  installDom();
  const root = el("div");
  root.append(el("div", "who"), el("div", "text"));
  const { clock, time } = fakeClock();
  const subtitles = makeSubtitles(root, { clock, speed: () => 1 });
  subtitles.show({ seq: 4, by: "narrator", text: "One. Two. Three.", ms: 3000 }, "narrator");
  subtitles.show({ seq: 5, by: "luca", name: "Luca", text: "Stop.", ms: 1000 }, "figure");
  time.advance(5000);
  assert.deepEqual(
    root.querySelector(".text").children.map((c) => c.textContent),
    ["Stop."],
  );
});
