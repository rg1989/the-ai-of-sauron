// Who this screen is: a scripted screen names its client id in the URL (?client=guest-1), so its requests and its
// event stream are the same player as the bot that drives that seat; any other screen keeps its stored id.
import { test } from "node:test";
import assert from "node:assert/strict";
import { pickClientId } from "../../web/js/net/me.js";

test("a ?client= in the URL is the id", () => {
  assert.equal(pickClientId("?mute=1&client=guest-1", "c-old"), "guest-1");
});

test("without one the stored id stays", () => {
  assert.equal(pickClientId("?mute=1&name=Nina", "c-old"), "c-old");
  assert.equal(pickClientId("", null), null);
});

test("a blank or odd client is ignored and a long one is cut to 64", () => {
  assert.equal(pickClientId("?client=%20%20", "c-old"), "c-old");
  assert.equal(pickClientId("?client=a%20b", "c-old"), "c-old");
  assert.equal(pickClientId(`?client=${"x".repeat(80)}`, null), "x".repeat(64));
});

// Menu playtest: after a server restart the host's name (given in Multiplayer's name question) was gone: the lobby
// read "someone (host)" and the guest "The host is choosing a story". The page keeps the name it gave and gives it
// again to a server that does not know it.
test("the name to send at boot: the URL's, else the kept one when the server has none", async () => {
  const { keepName, keptName, nameToSend } = await import("../../web/js/net/me.js");
  const data = new Map();
  globalThis.localStorage = {
    getItem: (k) => data.get(k) ?? null,
    setItem: (k, v) => data.set(k, String(v)),
  };
  assert.equal(keptName(), null);
  keepName("  Roman ");
  assert.equal(keptName(), "Roman");
  assert.equal(nameToSend({ url: "Nina", server: "", kept: "Roman" }), "Nina");
  assert.equal(nameToSend({ url: null, server: "", kept: "Roman" }), "Roman");
  assert.equal(nameToSend({ url: null, server: "Roman", kept: "Roman" }), null);
  assert.equal(nameToSend({ url: null, server: "", kept: null }), null);
  delete globalThis.localStorage;
});
