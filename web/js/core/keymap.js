// The game's keys, and the ones the player chose for this browser (Settings > Keys, docs/SPEC.md 5b). Kept in
// localStorage "keys" as {action: key}; a stored value that is broken, names a fixed key or puts two actions on
// one key is not used (the defaults are). Esc and Enter are fixed and never an action's key. A key is the event's
// key in lower case (" " for Space); a key whose letter no action has is also looked up by its place on the
// keyboard (event.code "KeyA" is "a"), so the keys work with another keyboard layout.
//
//   ACTIONS                          [{id, label, key}] every action, in order, with its key out of the box
//   defaults() -> {action: key|null}
//   current() -> {action: key|null}  this browser's keys
//   keyOf(action) -> key | null
//   actionOf(event) -> action | null    a keydown's action; null with Ctrl, Cmd or Alt (the browser's)
//   actionOfKey(event) -> action | null the same with any modifier (a keyup)
//   rebind(action, key) -> bool      `action` on `key`; an action that had that key takes `action`'s old one
//   reset()                          back to the defaults
//   onKeysChange(fn(keys)) -> off()  heard after every rebind and reset
//   keyName(key) -> text             "W", "Space", "Up arrow", "None"

export const ACTIONS = [
  { id: "panUp", label: "Move the map up", key: "w" },
  { id: "panLeft", label: "Move the map left", key: "a" },
  { id: "panDown", label: "Move the map down", key: "s" },
  { id: "panRight", label: "Move the map right", key: "d" },
  { id: "turnLeft", label: "Turn the board left", key: "q" },
  { id: "turnRight", label: "Turn the board right", key: "e" },
  { id: "skip", label: "Skip the line", key: "n" },
  { id: "talk", label: "Hold to talk", key: "v" },
  { id: "endTurn", label: "End my turn", key: null },
  { id: "sneak", label: "Sneak, or walk normally (outside a fight)", key: "z" },
  { id: "sheet", label: "Character sheet", key: "c" },
  { id: "inventory", label: "Inventory", key: "i" },
  { id: "spellbook", label: "Spellbook", key: "k" },
];

const STORE = "keys";
const FIXED = new Set(["escape", "enter", "tab", "shift", "control", "alt", "meta", "capslock", "dead", ""]);
const NAMES = {
  " ": "Space",
  "arrowup": "Up arrow",
  "arrowdown": "Down arrow",
  "arrowleft": "Left arrow",
  "arrowright": "Right arrow",
  "backspace": "Backspace",
};
const listeners = new Set();

export function defaults() {
  return Object.fromEntries(ACTIONS.map((a) => [a.id, a.key]));
}

function usable(key) {
  return typeof key === "string" && !FIXED.has(key);
}

function storage() {
  try {
    return globalThis.localStorage || null;
  } catch {
    return null;
  }
}

let cachedRaw = undefined;
let cachedKeys = null;

function rawStored() {
  try {
    return storage()?.getItem(STORE) ?? null;
  } catch {
    return null;
  }
}

function parseStored(raw) {
  try {
    const value = JSON.parse(raw || "null");
    return value && typeof value === "object" && !Array.isArray(value) ? value : null;
  } catch {
    return null;
  }
}

function hasTwinKeys(keys) {
  const taken = Object.values(keys).filter((key) => key !== null);
  return new Set(taken).size !== taken.length;
}

function readCached() {
  const raw = rawStored();
  if (raw === cachedRaw && cachedKeys) return cachedKeys;
  cachedRaw = raw;
  const saved = parseStored(raw);
  const keys = defaults();
  if (saved) {
    for (const id of Object.keys(keys)) {
      if (usable(saved[id]) || saved[id] === null) keys[id] = saved[id];
    }
  }
  cachedKeys = hasTwinKeys(keys) ? defaults() : keys;
  return cachedKeys;
}

export function current() {
  return { ...readCached() };
}

function save(keys) {
  const serialized = JSON.stringify(keys);
  cachedRaw = serialized;
  cachedKeys = { ...keys };
  try {
    storage()?.setItem(STORE, serialized);
  } catch {
    // a page without storage keeps its keys for this visit only: they are the defaults again on reload
  }
  for (const fn of listeners) fn({ ...keys });
}

export function keyOf(action) {
  const keys = readCached();
  return action in keys ? keys[action] : null;
}

function actionOn(keys, key) {
  if (!usable(key)) return null;
  return Object.keys(keys).find((id) => keys[id] === key) || null;
}

function lookUp(event) {
  const keys = readCached();
  const found = actionOn(keys, String(event.key || "").toLowerCase());
  if (found) return found;
  const place = /^Key([A-Z])$/.exec(event.code || "");
  return place ? actionOn(keys, place[1].toLowerCase()) : null;
}

export function actionOf(event) {
  if (event.ctrlKey || event.metaKey || event.altKey) return null;
  return lookUp(event);
}

export function actionOfKey(event) {
  return lookUp(event);
}

export function rebind(action, key) {
  const keys = current();
  if (!(action in keys) || !usable(key)) return false;
  const other = actionOn(keys, key);
  if (other && other !== action) keys[other] = keys[action];
  keys[action] = key;
  save(keys);
  return true;
}

export function reset() {
  save(defaults());
}

export function onKeysChange(fn) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

export function keyName(key) {
  if (key === null || key === undefined) return "None";
  if (NAMES[key]) return NAMES[key];
  return key.length === 1 ? key.toUpperCase() : key.charAt(0).toUpperCase() + key.slice(1);
}
