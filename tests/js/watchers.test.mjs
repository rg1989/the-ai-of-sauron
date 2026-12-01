// A player with no hero shows as watching, by name or as "someone" (web/js/ui/watchers.js).
import assert from "node:assert/strict";
import test from "node:test";

import { playerLabel, watchersLine } from "../../web/js/ui/watchers.js";

test("a player's label says host, watching and away, and never shows a client id", () => {
  assert.equal(playerLabel({ id: "host", name: "Roman", host: true, online: true }), "Roman (host)");
  assert.equal(playerLabel({ id: "c-0fc0", name: "", watching: true, online: true }), "someone (watching)");
  assert.equal(playerLabel({ id: "g", name: "Ana", watching: true, online: false }), "Ana (watching, away)");
  assert.equal(playerLabel({ id: "g", name: "Nina", online: true }), "Nina");
});

test("in play the online watchers are listed; my own screen says I am watching", () => {
  const state = {
    players: [
      { id: "host", name: "Roman", watching: false, online: true },
      { id: "c-0fc0", name: "", watching: true, online: true },
      { id: "w2", name: "Ana", watching: true, online: true },
      { id: "w3", name: "Bo", watching: true, online: false },
    ],
  };
  assert.equal(watchersLine(state, "host"), "Watching: someone, Ana");
  assert.equal(watchersLine(state, "w2"), "You are watching, with someone");
  assert.equal(watchersLine({ players: [] }, "host"), "");
});
