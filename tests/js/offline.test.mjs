// The cover over a lost connection (web/js/ui/offline.js; owner, 2026-11-22: "a proper overlay that blocks
// everything, says the connection was lost, retries, and goes on by itself once the server is back").
import { test } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { makeOffline } from "../../web/js/ui/offline.js";

test("the cover shows after a short grace, blocks the page, and goes when the server is back", async () => {
  installDom();
  const root = el("div");
  let retried = 0;
  const offline = makeOffline(root, { graceMs: 0, retry: () => retried++ });
  assert.equal(root.hidden, true);
  offline.down();
  await new Promise((r) => setTimeout(r, 5));
  assert.equal(root.hidden, false);
  assert.ok(offline.isDown());
  root.querySelector("button").click();
  assert.equal(retried, 1, "Try again now reopens the connection");
  offline.up();
  assert.equal(root.hidden, true);
  assert.ok(!offline.isDown());
});

test("a drop that mends within the grace shows nothing", async () => {
  installDom();
  const root = el("div");
  const offline = makeOffline(root, { graceMs: 20, retry: () => {} });
  offline.down();
  offline.up();
  await new Promise((r) => setTimeout(r, 30));
  assert.equal(root.hidden, true);
});
