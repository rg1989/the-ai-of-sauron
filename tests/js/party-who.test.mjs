// Who plays a hero, on its party card (play-1 finding 19: "Nina / Nina").
import { test } from "node:test";
import assert from "node:assert/strict";
import { whoLine } from "../../web/js/ui/party.js";

test("another player's hero says who plays it", () => {
  assert.equal(whoLine({ owner: "Nina" }), "played by Nina");
  assert.equal(whoLine({ owner: "Nina", away: true }), "played by Nina · away");
  assert.equal(whoLine({ owner: "" }), "another player");
});

test("my own hero says you", () => {
  assert.equal(whoLine({ mine: true, owner: "Roman" }), "you");
  assert.equal(whoLine({ mine: true, covered: true, owner: "Nina" }), "you, for Nina");
});
