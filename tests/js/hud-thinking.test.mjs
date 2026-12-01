// The thinking mark says how long a slow answer has taken (play-2 finding 16: one answer took 57 s and the only sign
// was "The DM is thinking").
import { test } from "node:test";
import assert from "node:assert/strict";
import { thinkingWords } from "../../web/js/ui/hud.js";

test("a short wait is the plain mark", () => {
  assert.equal(thinkingWords(3000), "The DM is thinking");
});

test("a longer one says it is still thinking, then for how long", () => {
  assert.equal(thinkingWords(15000), "The DM is still thinking");
  assert.equal(thinkingWords(41400), "The DM is still thinking (41 s)");
});
