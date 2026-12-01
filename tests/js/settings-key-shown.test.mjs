// The host can tell which key is set (docs/SPEC.md 5b; the owner, 2026-11-16: "showing that a masked key with just
// the few of the beginning and last values in the UI"): the server sends a mask ("shown") and where the key comes
// from ("from"); the DM and Voices tabs show them in the list and beside the key field. The field itself is never
// filled, and a key that is not set reads "not set".
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";

import { installDom } from "./fake-dom.mjs";
import { fakeServer, fakeStorage, flush, hostView, panel, paneOn, useStorage } from "./settings-fakes.mjs";

beforeEach(() => {
  installDom();
  useStorage(fakeStorage());
});

function viewWithKeys() {
  const view = hostView();
  const by = Object.fromEntries(view.brain.providers.map((p) => [p.id, p]));
  Object.assign(by.glm, { shown: "zai-…9f3c", from: "the environment" });
  Object.assign(by.openai, { shown: "sk-p…Qz81", from: "typed here" });
  Object.assign(by.claude, { shown: "", from: "" });
  const eleven = view.voice.engines.find((e) => e.id === "elevenlabs");
  Object.assign(eleven, { key: "set", ready: true, shown: "el_4…77aa", from: "the environment" });
  return view;
}

async function opened(tab) {
  const made = panel({ server: fakeServer({ view: viewWithKeys() }) });
  made.settings.open(tab);
  await flush();
  const pane = paneOn(made.root);
  const choice = (id) => pane.querySelectorAll(".choice").find((b) => b.dataset.id === id);
  return { ...made, pane, choice };
}

test("the list shows each provider's masked key, and none for a provider without a key", async () => {
  const { choice } = await opened("dm");
  assert.equal(choice("glm").querySelector(".choice-key").textContent, "zai-…9f3c");
  assert.equal(choice("openai").querySelector(".choice-key").textContent, "sk-p…Qz81");
  assert.equal(choice("claude").querySelector(".choice-key"), null);
  assert.match(choice("claude").textContent, /not set up/);
});

test("the open provider shows its masked key and where it comes from beside an empty key field", async () => {
  const { pane, choice } = await opened("dm");
  const status = () => pane.querySelector(".key-status");
  assert.equal(status().textContent, "zai-…9f3c, from the environment");
  assert.ok(status().classList.contains("is-set"));
  assert.equal(pane.querySelector(".key-input").value, "");
  choice("openai").click();
  assert.equal(status().textContent, "sk-p…Qz81, typed here");
  assert.equal(pane.querySelector(".key-input").value, "");
  choice("claude").click();
  assert.equal(status().textContent, "not set");
  assert.ok(status().classList.contains("not-set"));
});

test("a server that sends no mask still reads set", async () => {
  const made = panel({ server: fakeServer() });
  made.settings.open("dm");
  await flush();
  assert.equal(paneOn(made.root).querySelector(".key-status").textContent, "set");
});

test("the Voices tab shows the ElevenLabs key the same way", async () => {
  const { pane, choice } = await opened("voices");
  assert.equal(choice("elevenlabs").querySelector(".choice-key").textContent, "el_4…77aa");
  assert.equal(choice("kokoro").querySelector(".choice-key"), null);
  choice("elevenlabs").click();
  assert.equal(pane.querySelector(".key-status").textContent, "el_4…77aa, from the environment");
});

test("the notes say a key shows only its first and last characters", async () => {
  const { pane } = await opened("dm");
  assert.match(pane.textContent, /shown only as their first and last characters/);
});
