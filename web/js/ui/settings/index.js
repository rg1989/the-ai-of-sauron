// The settings panel (docs/SPEC.md 5b "Settings"): one panel with tabs, opened from the title, the lobby and the
// game menu. Sound and Keys are this browser's and every player has them; Game too (the table's levels, which a guest
// reads and the host chooses, from the snapshot); DM, Voices and Usage are the host's (a guest never sees them, and
// never asks the server for them). The panel scrolls inside itself and stands at
// the left, clear of the roll card. Close, Esc (unless a key is being chosen: then Esc keeps the old key) shut it
// and empty a typed API key that was not saved. While the panel is open its own keydown handler (on the window, in
// the capture phase) hears keys first: a key being chosen in Keys, and Esc, go no further; every other key stops
// at the window's capture phase, so the game behind (talk, skip, End my turn, the camera keys) hears nothing,
// while the panel's fields still type and another question's own capture listener (the confirm) still hears it.
//
//   makeSettings({root, post, get, latest, isHost, voice, music?, toast, target?, onChange?}) -> {open(tab), close(),
//                                                                             render(latest), isOpen()}
//     root: <div id="settings" hidden>; post(kind, body) -> {ok, data, error} (net/api.js post); get(path) -> JSON
//     or null; latest() -> the newest snapshot; isHost() -> bool; voice: play/audio.js makeVoice; music:
//     play/music.js makeMusic (Sound's "Music volume"); toast(text, {calm}); target: where keys are heard (default:
//     the window); onChange(open): told at every open and close (the play screen pauses while the panel is open
//     over it, play/pause.js)
//     tabs: "sound", "game", "dm", "voices", "usage", "keys"

import { make, clear } from "../dom.js";
import { makeSoundTab } from "./sound.js";
import { makeGameTab } from "./game.js";
import { makeDmTab } from "./dm.js";
import { makeVoicesTab } from "./voices.js";
import { makeUsageTab } from "./usage.js";
import { makeKeysTab } from "./keys.js";

const TABS = [
  { id: "sound", name: "Sound", everyone: true },
  { id: "game", name: "Game", everyone: true }, // a guest reads the levels (settings/game.js)
  { id: "dm", name: "DM", everyone: false },
  { id: "voices", name: "Voices", everyone: false },
  { id: "usage", name: "Usage", everyone: false },
  { id: "keys", name: "Keys", everyone: true },
];

function frame(root, close) {
  clear(root);
  const closeButton = make("button", { className: "plain close", text: "Close", attrs: { type: "button" } });
  closeButton.addEventListener("click", close);
  const nav = make("div", { className: "tabs", attrs: { "role": "tablist", "aria-label": "Settings" } });
  const body = make("div", { className: "panes" });
  const panel = make("div", { className: "panel", attrs: { "role": "dialog", "aria-label": "Settings" } }, [
    make("header", {}, [make("h2", { text: "Settings" }), closeButton]),
    nav,
    body,
  ]);
  root.append(panel);
  return { nav, body };
}

function tabParts(nav, body, choose) {
  const parts = {};
  for (const tab of TABS) {
    const button = make("button", {
      className: "tab",
      text: tab.name,
      attrs: { "type": "button", "role": "tab", "aria-selected": "false" },
    });
    button.dataset.tab = tab.id;
    button.dataset.sfx = "page";
    button.addEventListener("click", () => choose(tab.id));
    const pane = make("section", { className: `pane pane-${tab.id}`, attrs: { role: "tabpanel" } });
    pane.hidden = true;
    nav.append(button);
    body.append(pane);
    parts[tab.id] = { tab, button, pane };
  }
  return parts;
}

function makeTabs(parts, { post, get, voice, music, toast, isHost }) {
  return {
    sound: makeSoundTab({ pane: parts.sound.pane, voice, music }),
    game: makeGameTab({ pane: parts.game.pane, post, isHost, toast }),
    dm: makeDmTab({ pane: parts.dm.pane, post, get, toast }),
    voices: makeVoicesTab({ pane: parts.voices.pane, post, get, toast }),
    usage: makeUsageTab({ pane: parts.usage.pane, get }),
    keys: makeKeysTab({ pane: parts.keys.pane }),
  };
}

export function makeSettings(options) {
  const { root, post, get, latest, isHost, voice, music = null, toast, target = globalThis } = options;
  const onChange = options.onChange || (() => {});
  let shownTab = null;
  const { nav, body } = frame(root, close);
  const parts = tabParts(nav, body, show);
  const tabs = makeTabs(parts, { post, get, voice, music, toast, isHost });
  const allowed = (id) => Boolean(parts[id]) && (parts[id].tab.everyone || isHost());

  function showTabs() {
    for (const { tab, button } of Object.values(parts)) button.hidden = !(tab.everyone || isHost());
  }

  function show(id) {
    const next = allowed(id) ? id : "sound";
    if (shownTab === "keys" && next !== "keys") tabs.keys.hide();
    shownTab = next;
    for (const [tabId, part] of Object.entries(parts)) {
      part.pane.hidden = tabId !== next;
      part.button.classList.toggle("chosen", tabId === next);
      part.button.setAttribute("aria-selected", tabId === next ? "true" : "false");
    }
    if (next === "game") tabs.game.render(latest());
    else tabs[next].show();
  }

  function open(tab = "sound") {
    showTabs();
    root.hidden = false;
    show(tab);
    onChange(true);
  }

  function emptyKeys() {
    for (const input of root.querySelectorAll(".key-input")) input.value = "";
  }

  function close() {
    if (shownTab === "keys") tabs.keys.hide();
    emptyKeys();
    root.hidden = true;
    onChange(false);
  }

  function render(state) {
    showTabs();
    tabs.game.render(state || latest());
    if (!root.hidden && !allowed(shownTab)) show("sound");
  }

  function heard(event) {
    if (root.hidden) return;
    if (shownTab === "keys" && tabs.keys.listening()) return tabs.keys.press(event);
    if (event.key !== "Escape") {
      event.stopPropagation(); // the game behind hears nothing; the key still types in a field
      return undefined;
    }
    event.preventDefault();
    event.stopImmediatePropagation();
    close();
    return undefined;
  }

  target.addEventListener?.("keydown", heard, true);
  return { open, close, render, isOpen: () => !root.hidden };
}
