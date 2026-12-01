// How long beats stay up, and the sound flags of the page (mute, speed).
import { test } from "node:test";
import assert from "node:assert/strict";
import { lineMs, soundFlags, ROLL_MS, TITLE_MS, VOICE_START_MS } from "../../web/js/play/timing.js";

test("the fixed holds of the spec", () => {
  assert.equal(ROLL_MS, 1600);
  assert.equal(TITLE_MS, 2500);
  assert.equal(VOICE_START_MS, 20000);
});

test("a line lasts its ms, divided by the speed", () => {
  assert.equal(lineMs({ text: "Hi", ms: 2300 }, 1), 2300);
  assert.equal(lineMs({ text: "Hi", ms: 2300 }, 4), 575);
});

test("a line without ms gets a reading time from its length", () => {
  assert.equal(lineMs({ text: "x".repeat(100) }, 1), 5500);
  assert.equal(lineMs({ text: "Hi" }, 1), 2500);
});

test("mute: ?mute=1 or localStorage muted = 'true'", () => {
  const storage = (value) => ({ getItem: () => value });
  assert.equal(soundFlags("?mute=1", storage(null)).muted, true);
  assert.equal(soundFlags("", storage("true")).muted, true);
  assert.equal(soundFlags("", storage("false")).muted, false);
  assert.equal(soundFlags("", null).muted, false);
});

test("speed: ?speed=n, default 1, nonsense ignored", () => {
  assert.equal(soundFlags("?mute=1&speed=6", null).speed, 6);
  assert.equal(soundFlags("", null).speed, 1);
  assert.equal(soundFlags("?speed=abc", null).speed, 1);
  assert.equal(soundFlags("?speed=-2", null).speed, 1);
});
