// Which screen this page shows, and the words and keys of the menu screens, pure (docs/SPEC.md 5b). The host sees
// his own menu screens (the title, "Choose your story", the name question) in a fresh tab, in every phase; a tab
// that entered a lobby or a game stays there (the mark is in the tab's sessionStorage, so a reload keeps it). A
// guest never sees the title: with no game chosen the guest waits, else the guest's page follows the phase.
//
//   viewOf(state, {meId, entered, local}) -> "boot" | "title" | "stories" | "saves" | "name" | "waiting" | "lobby"
//     | "play"    local: the host's own menu screen ("title", "stories", "saves" or "name")
//   MENU_VIEWS                          the views drawn by the menu screens (web/js/ui/menus.js)
//   titleEntries(state) -> [{id, label, sub}]          continue (a lobby or a game in play), new, load, multi,
//                                                      settings
//   gameMenuEntries({host, muted, rest, play}) -> [{id, label, sub}]   resume, save (the host, in play), load (the
//                                                      host), rest-short and rest-long (rest: this screen
//                                                      plays a seat, in play, out of a fight), settings, keys, sound,
//                                                      main (the host only)
//   menuKey(key, {view, typing, menuOpen, settingsOpen, confirmOpen, drawerOpen, shift})
//     -> "up" | "down" | "enter" | "back" | "menu" | "close" | "drawer" | "swallow" | null
//     "swallow": nothing else on the page hears the key; null: the page's other handlers do as they do
//   makeEntered(store) -> {get(), set(on)}             the tab's "entered" mark (sessionStorage; a store that
//                                                      throws keeps it in memory)
//   enteredFromUrl(search) -> bool                     ?enter=1: a scripted screen enters at once

import { isHost } from "./seats.js";
import { REST_KINDS } from "./heroes/rest.js";

export const MENU_VIEWS = new Set(["title", "stories", "saves", "name", "waiting"]);

export function viewOf(state, { meId, entered, local }) {
  if (!state) return "boot";
  if (!isHost(state, meId)) return state.phase === "menu" ? "waiting" : state.phase;
  if (state.phase !== "menu" && entered) return state.phase;
  return local || "title";
}

function storyName(state) {
  return state.campaign && state.campaign.name ? state.campaign.name : "";
}

function continueEntry(state) {
  const name = storyName(state);
  const where = state.phase === "play" ? "where you left it" : "the party is gathering";
  const sub = name ? `${name}: ${where}` : where.charAt(0).toUpperCase() + where.slice(1);
  return { id: "continue", label: "Continue", sub };
}

export function titleEntries(state) {
  const entries = [];
  if (state && (state.phase === "play" || state.phase === "lobby")) entries.push(continueEntry(state));
  else if (state && state.last_save)
    entries.push({ id: "continue-save", label: "Continue", sub: state.last_save.name });
  entries.push({ id: "new", label: "New Adventure", sub: "Choose a story" });
  entries.push({ id: "load", label: "Load Game", sub: "Your saved games, by character" });
  entries.push({ id: "multi", label: "Multiplayer", sub: "Friends join from their own computer" });
  entries.push({ id: "settings", label: "Settings", sub: "Sound, the Dungeon Master, voices and keys" });
  return entries;
}

export function gameMenuEntries({ host, muted, rest = false, play = false }) {
  const entries = [{ id: "resume", label: "Resume", sub: "Back to the game" }];
  if (host && play) entries.push({ id: "save", label: "Save game", sub: "Kept under your character's name" });
  if (host) entries.push({ id: "load", label: "Load game", sub: "Your saved games, by character" });
  if (rest)
    entries.push(...REST_KINDS.map((one) => ({ id: `rest-${one.kind}`, label: one.label, sub: one.sub })));
  entries.push(
    { id: "settings", label: "Settings", sub: "Sound, the Dungeon Master, voices and keys" },
    { id: "keys", label: "Key bindings", sub: "The keys the game uses, and changing them" },
    {
      id: "sound",
      label: muted ? "Sound: off" : "Sound: on",
      sub: muted ? "Turn the sound on" : "Mute the game",
    },
  );
  if (host) entries.push({ id: "main", label: "Leave game", sub: "To the main menu. Your game is saved." });
  return entries;
}

const ARROWS = { ArrowUp: "up", ArrowDown: "down" };

// Tab moves the mark like Down (Shift+Tab like Up), so the focus ring and the mark stay on the same entry.
function tabKey(shift) {
  return shift ? "up" : "down";
}

function openMenuKey(key, shift) {
  if (key === "Escape") return "close";
  if (key === "Tab") return tabKey(shift);
  if (ARROWS[key]) return ARROWS[key];
  if (key === "Enter") return "enter";
  return "swallow";
}

// The title's entries and the stories' buttons: the arrows and Tab move, Enter chooses (menu critic: on the stories
// Enter did nothing and Tab could not reach "Play this story").
function listKey(key, shift) {
  if (key === "Tab") return tabKey(shift);
  if (ARROWS[key]) return ARROWS[key];
  if (key === "Enter") return "enter";
  return "swallow";
}

function boardKey(key, { typing, drawerOpen }) {
  if (key !== "Escape" || typing) return null;
  return drawerOpen ? "drawer" : "menu";
}

function menuScreenKey(key, { view, typing, shift }) {
  if (key === "Escape" && (view === "stories" || view === "saves" || view === "name")) return "back";
  if (key === "Escape" && view === "waiting") return "menu";
  if (typing) return null;
  return ["title", "stories", "saves"].includes(view) ? listKey(key, shift) : "swallow";
}

export function menuKey(key, context) {
  const { view, menuOpen, settingsOpen, confirmOpen } = context;
  if (settingsOpen || confirmOpen) return null;
  if (menuOpen) return openMenuKey(key, context.shift);
  if (view === "lobby" || view === "play") return boardKey(key, context);
  return MENU_VIEWS.has(view) ? menuScreenKey(key, context) : null;
}

const KEY = "dm-entered";

function read(store) {
  try {
    return store ? store.getItem(KEY) === "1" : false;
  } catch {
    return null;
  }
}

export function makeEntered(store) {
  let kept = read(store) === true;
  return {
    get: () => kept,
    set(on) {
      kept = Boolean(on);
      try {
        if (store) store.setItem(KEY, kept ? "1" : "0");
      } catch {
        // a tab whose storage throws keeps the mark in memory only
      }
    },
  };
}

export function enteredFromUrl(search) {
  return new URLSearchParams(search || "").get("enter") === "1";
}
