// Settings > DM and Settings > Voices (web/js/ui/settings/service.js, docs/SPEC.md 5b): the providers and engines
// as the server lists them; a click opens one, "Use" makes it the one in use; one that is not ready reads "not set
// up" and cannot be used; Save sends exactly what
// changed and never an empty key; the key field is a password field that is never filled from the view and is
// emptied after Save; Test shows "Works (1.2 s)" or the reason.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";

import { installDom } from "./fake-dom.mjs";
import {
  buttonNamed,
  fakeServer,
  fakeStorage,
  flush,
  hostView,
  panel,
  paneOn,
  useStorage,
} from "./settings-fakes.mjs";

beforeEach(() => {
  installDom();
  useStorage(fakeStorage());
});

async function opened(tab, server = fakeServer()) {
  const made = panel({ server });
  made.settings.open(tab);
  await flush();
  const pane = paneOn(made.root);
  const choice = (id) => pane.querySelectorAll(".choice").find((b) => b.dataset.id === id);
  const field = (name) => pane.querySelector(`.${name}-input`);
  const save = async () => {
    buttonNamed(pane, "Save").click();
    await flush();
  };
  const useButton = () => pane.querySelector(".use");
  return { ...made, pane, choice, field, save, useButton };
}

test("the DM tab lists the providers, the chosen one marked, a provider without its key reads not set up", async () => {
  const { pane, choice, server } = await opened("dm");
  assert.deepEqual(server.gets, ["/api/settings"]);
  assert.deepEqual(
    pane.querySelectorAll(".choice").map((b) => b.dataset.id),
    ["glm", "claude", "openai", "custom"],
  );
  assert.ok(choice("glm").classList.contains("in-use"));
  assert.match(choice("glm").textContent, /in use/);
  assert.match(choice("claude").textContent, /not set up/);
  assert.ok(choice("claude").classList.contains("off"));
  assert.match(
    pane.textContent,
    /kept on the host's computer and shown only as their first and last characters/,
  );
});

test("a provider that is not ready cannot be chosen: its click opens it for its key, Save sends no choice", async () => {
  const { choice, field, save, server, useButton } = await opened("dm");
  choice("claude").click();
  assert.ok(choice("claude").classList.contains("open"));
  assert.ok(choice("glm").classList.contains("in-use"));
  assert.equal(useButton().textContent, "Not set up");
  assert.equal(useButton().disabled, true);
  useButton().click(); // the fake DOM clicks a disabled button too: the tab itself refuses
  await flush();
  assert.deepEqual(server.posts, []);
  assert.ok(field("key"), "its key can be typed");
  field("key").value = "test-key";
  await save();
  assert.deepEqual(server.posts, [["settings", { brain: { provider: { id: "claude", key: "test-key" } } }]]);
});

test("opening a ready provider does not choose it; Use as the DM sends only the choice", async () => {
  const { choice, server, toasts, useButton } = await opened("dm");
  assert.equal(useButton().textContent, "In use");
  choice("openai").click();
  assert.deepEqual(server.posts, []);
  assert.equal(useButton().textContent, "Use as the DM");
  useButton().click();
  await flush();
  assert.deepEqual(server.posts, [["settings", { brain: { chosen: "openai" } }]]);
  assert.ok(toasts.some(([text]) => /OpenAI is in use now/.test(text)));
});

test("Save sends exactly what changed: a model typed over, Custom's address; an unchanged field is not sent", async () => {
  const { choice, field, save, server } = await opened("dm");
  field("model").value = "glm-5";
  await save();
  choice("custom").click();
  assert.equal(field("address").value, "http://localhost:11434/v1");
  field("address").value = "http://localhost:1234/v1";
  await save();
  assert.deepEqual(server.posts, [
    ["settings", { brain: { provider: { id: "glm", model: "glm-5" } } }],
    ["settings", { brain: { provider: { id: "custom", address: "http://localhost:1234/v1" } } }],
  ]);
});

test("nothing changed: Save sends nothing and says so", async () => {
  const { save, server, pane } = await opened("dm");
  await save();
  assert.deepEqual(server.posts, []);
  assert.match(pane.textContent, /Nothing to save/);
});

test("the key field is a password field, empty, never filled from the view, emptied after Save", async () => {
  const { field, save, pane, server } = await opened("dm");
  const key = field("key");
  assert.equal(key.attributes.type, "password");
  assert.equal(key.value, "");
  assert.match(pane.querySelector(".key-status").textContent, /^set$/);
  key.value = "  test-key  ";
  await save();
  assert.equal(server.posts[0][1].brain.provider.key, "test-key");
  assert.equal(field("key").value, "");
  field("key").value = "   ";
  await save();
  assert.equal(server.posts.length, 1, "an empty key is never sent");
});

test("a refused Save shows the reason and still empties the key field", async () => {
  const server = fakeServer({
    answers: () => ({ ok: false, status: 403, data: null, error: "Only the host can do that." }),
  });
  const { field, save, pane } = await opened("dm", server);
  field("key").value = "test-key";
  await save();
  assert.match(pane.textContent, /Only the host can do that/);
  assert.equal(field("key").value, "");
});

test("Test shows Works with the time, or the reason", async () => {
  let reply = { ok: true, seconds: 1.234 };
  const server = fakeServer({ answers: () => ({ ok: true, status: 200, data: reply, error: null }) });
  const { pane, server: s } = await opened("dm", server);
  buttonNamed(pane, "Test").click();
  await flush();
  assert.deepEqual(s.posts, [["settings_test", { what: "brain", id: "glm" }]]);
  assert.equal(pane.querySelector(".test-line").textContent, "Works (1.2 s)");
  reply = { ok: false, why: "The key was refused." };
  buttonNamed(pane, "Test").click();
  await flush();
  assert.equal(pane.querySelector(".test-line").textContent, "The key was refused.");
});

test("Test after typing a key saves the key first, then tests", async () => {
  const server = fakeServer({
    answers: (kind) =>
      kind === "settings_test"
        ? { ok: true, status: 200, data: { ok: true, seconds: 2 }, error: null }
        : { ok: true, status: 200, data: hostView(), error: null },
  });
  const { pane, choice, field } = await opened("dm", server);
  choice("claude").click();
  field("key").value = "test-key";
  buttonNamed(pane, "Test").click();
  await flush();
  assert.deepEqual(server.posts, [
    ["settings", { brain: { provider: { id: "claude", key: "test-key" } } }],
    ["settings_test", { what: "brain", id: "claude" }],
  ]);
});

test("the Voices tab: Kokoro, ElevenLabs and Off; ElevenLabs not set up; its key goes the same way", async () => {
  const { pane, choice, field, save, server, useButton } = await opened("voices");
  assert.deepEqual(
    pane.querySelectorAll(".choice").map((b) => b.dataset.id),
    ["kokoro", "elevenlabs", "off"],
  );
  assert.ok(choice("kokoro").classList.contains("in-use"));
  assert.match(choice("elevenlabs").textContent, /not set up/);
  assert.equal(field("key"), null, "Kokoro has no key");
  choice("elevenlabs").click();
  assert.equal(useButton().disabled, true);
  assert.equal(field("key").attributes.type, "password");
  assert.equal(field("key").value, "");
  field("key").value = "test-key";
  await save();
  choice("off").click();
  assert.equal(useButton().textContent, "Use this voice");
  useButton().click();
  await flush();
  assert.deepEqual(server.posts, [
    ["settings", { voice: { key: "test-key" } }],
    ["settings", { voice: { chosen: "off" } }],
  ]);
});

test("the Voices Test voices one line of the engine looked at", async () => {
  const server = fakeServer({
    answers: () => ({ ok: true, status: 200, data: { ok: true, seconds: 0.8 }, error: null }),
  });
  const { pane, choice } = await opened("voices", server);
  choice("off").click();
  choice("kokoro").click();
  buttonNamed(pane, "Test").click();
  await flush();
  assert.deepEqual(server.posts, [["settings_test", { what: "voice", id: "kokoro" }]]);
  assert.equal(pane.querySelector(".test-line").textContent, "Works (0.8 s)");
});

test("a server that does not answer the settings says so", async () => {
  const server = fakeServer();
  server.get = async () => null;
  const { pane } = await opened("dm", server);
  assert.match(pane.textContent, /could not be read/);
});

test("Use sends the choice with what was typed into its fields, and the key field is emptied", async () => {
  const { choice, field, server, useButton } = await opened("dm");
  choice("openai").click();
  field("model").value = "gpt-y";
  field("key").value = "test-key";
  useButton().click();
  await flush();
  assert.deepEqual(server.posts, [
    [
      "settings",
      { brain: { chosen: "openai", provider: { id: "openai", model: "gpt-y", key: "test-key" } } },
    ],
  ]);
  assert.equal(field("key").value, "");
});
