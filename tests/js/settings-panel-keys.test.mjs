// The open settings panel (web/js/ui/settings/index.js) keeps the game behind it still: no key reaches the play
// screen's or the board's own listeners (the talk key, skip, End my turn, W A S D), while another question's key
// (the confirm, heard in the window's capture phase too) still works. Close and Esc empty a typed key that was not
// saved. Its stylesheet centres it over every menu screen, keyed on body[data-view].
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

import { installDom } from "./fake-dom.mjs";
import { fakeStorage, flush, keyEvent, panel, paneOn, useStorage } from "./settings-fakes.mjs";

beforeEach(() => {
  installDom();
  useStorage(fakeStorage());
});

// A window with the two phases: every capture listener first (stopImmediatePropagation ends it), then, unless
// propagation was stopped, every bubble listener.
function phasedTarget() {
  const listeners = [];
  return {
    addEventListener(type, fn, capture = false) {
      listeners.push({ type, fn, capture: Boolean(capture) });
    },
    fire(type, event) {
      let halted = false;
      let stopped = false;
      event.stopImmediatePropagation = () => (halted = stopped = true);
      event.stopPropagation = () => (stopped = true);
      for (const phase of [true, false]) {
        for (const entry of listeners.filter((l) => l.type === type && l.capture === phase)) {
          if (halted || (!phase && stopped)) return;
          entry.fn(event);
        }
      }
    },
  };
}

function wiredPanel() {
  const made = panel();
  const target = phasedTarget();
  for (const fn of made.target.listeners.keydown || []) target.addEventListener("keydown", fn, true);
  const heard = { game: [], question: [] };
  target.addEventListener("keydown", (event) => heard.question.push(event.key), true);
  target.addEventListener("keydown", (event) => heard.game.push(event.key));
  return { ...made, target, heard };
}

test("with the panel open no key reaches the game behind it; a question's key still does", () => {
  const { settings, target, heard } = wiredPanel();
  settings.open("sound");
  for (const key of ["v", "n", "w", "Enter"]) {
    const event = keyEvent(key);
    target.fire("keydown", event);
    assert.equal(event.prevented, false, `${key}: typing and Tab still work`);
  }
  assert.deepEqual(heard.game, []);
  assert.deepEqual(heard.question, ["v", "n", "w", "Enter"]);
});

test("with the panel shut every key reaches the game", () => {
  const { target, heard } = wiredPanel();
  target.fire("keydown", keyEvent("v"));
  assert.deepEqual(heard.game, ["v"]);
});

async function typedKey() {
  const made = panel();
  made.settings.open("dm");
  await flush();
  const pane = paneOn(made.root);
  pane
    .querySelectorAll(".choice")
    .find((b) => b.dataset.id === "claude")
    .click();
  const field = pane.querySelector(".key-input");
  field.value = "test-key";
  return { ...made, field };
}

test("Close empties a typed key that was not saved", async () => {
  const { settings, field } = await typedKey();
  settings.close();
  assert.equal(field.value, "");
});

test("Esc empties a typed key that was not saved", async () => {
  const { target, field } = await typedKey();
  target.fire("keydown", keyEvent("Escape"));
  assert.equal(field.value, "");
});

test("the panel is centred over every menu screen, keyed on the view, never on a phase that does not exist", () => {
  const css = readFileSync(new URL("../../web/css/settings.css", import.meta.url), "utf8");
  for (const [, phase] of css.matchAll(/data-phase="([a-z]+)"/g)) {
    assert.ok(["menu", "lobby", "play"].includes(phase), `no phase "${phase}"`);
  }
  for (const view of ["title", "stories", "name", "waiting", "lobby"]) {
    assert.match(css, new RegExp(`body\\[data-view="${view}"\\] #settings`), view);
  }
});
