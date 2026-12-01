// Settings > Keys, for this browser (docs/SPEC.md 5b; like the old game's Keys tab): every action with its key. A
// click on a key reads "Press a key..." and the next key pressed is the action's new one (core/keymap.js rebind);
// the game's own key handlers never hear it. Esc keeps the old key; Enter and Esc are fixed; a key with Ctrl, Cmd
// or Alt is the browser's and is not taken. Two actions on one key swap, and the tab says so. "Back to the
// defaults". Below them the fixed keys and the mouse controls (board/controls.js), as a plain list.
//
//   makeKeysTab({pane}) -> {show(), hide(), listening(), press(event)}
//     press(event): a keydown while listening (index.js hands it over before anyone else hears it)

import { make, clear } from "../dom.js";
import { ACTIONS, current, keyName, onKeysChange, rebind, reset } from "../../core/keymap.js";
import { lead, note } from "./parts.js";

const MOUSE = [
  "Click on the board: walk there, attack, pick up, or speak to someone outside a fight.",
  "Drag with the left or middle button: move the map.",
  "Drag with the right button (or Alt and drag): turn and tilt the board.",
  "Wheel: zoom in and out, toward the pointer.",
];
const FIXED_LINE =
  "Esc opens the menu and goes back one screen; Enter sends what you typed. These two stay as they are.";
const MODIFIERS = new Set(["shift", "control", "alt", "meta", "capslock"]);
const FIXED = { enter: "Enter", escape: "Esc", tab: "Tab" };

function swapLine(other, key) {
  const label = ACTIONS.find((a) => a.id === other).label;
  return key ? `${label} is now on ${keyName(key)}.` : `${label} now has no key.`;
}

// What a key pressed while an action waits means: "ignore" (a modifier, or the browser's with Ctrl, Cmd or Alt),
// "cancel" (Esc), "fixed" (Enter, Tab) or "take".
function meaningOf(event) {
  const key = String(event.key || "").toLowerCase();
  if (MODIFIERS.has(key) || event.ctrlKey || event.metaKey || event.altKey) return { kind: "ignore", key };
  if (key === "escape") return { kind: "cancel", key };
  if (FIXED[key]) return { kind: "fixed", key };
  return { kind: "take", key };
}

function layout(pane) {
  const parts = {
    list: make("div", { className: "keys" }),
    said: make("p", { className: "set-line keys-line", attrs: { "aria-live": "polite" } }),
    resetButton: make("button", {
      className: "plain keys-reset",
      text: "Back to the defaults",
      attrs: { type: "button" },
    }),
  };
  const mouse = make(
    "ul",
    { className: "mouse" },
    MOUSE.map((text) => make("li", { text })),
  );
  pane.append(
    lead("Click a key, then press the new one. Two actions on one key swap."),
    parts.list,
    parts.said,
    parts.resetButton,
    note(FIXED_LINE),
    make("h3", { text: "Mouse" }),
    mouse,
  );
  return parts;
}

function keyRow(action, keys, listening, toggle) {
  const button = make("button", {
    className: `plain key${listening ? " listening" : ""}`,
    text: listening ? "Press a key..." : keyName(keys[action.id]),
    attrs: { "type": "button", "aria-label": `${action.label}: change the key` },
  });
  button.addEventListener("click", () => toggle(action.id));
  return make("div", { className: "keyrow" }, [
    make("span", { className: "key-label", text: action.label }),
    button,
  ]);
}

export function makeKeysTab({ pane }) {
  let waiting = null; // the action that waits for its new key
  let shown = false;
  const { list, said, resetButton } = layout(pane);

  function toggle(id) {
    waiting = waiting === id ? null : id;
    said.textContent = "";
    paint();
  }

  function paint() {
    const keys = current();
    clear(list);
    for (const action of ACTIONS) list.append(keyRow(action, keys, waiting === action.id, toggle));
  }

  function take(key) {
    const before = current();
    const other = Object.keys(before).find((id) => id !== waiting && before[id] === key);
    const moved = before[waiting];
    rebind(waiting, key);
    waiting = null;
    said.textContent = other ? swapLine(other, moved) : "";
    paint();
  }

  function press(event) {
    const meaning = meaningOf(event);
    if (meaning.kind === "ignore") return;
    event.preventDefault();
    event.stopImmediatePropagation();
    if (meaning.kind === "take") return take(meaning.key);
    if (meaning.kind === "fixed") {
      said.textContent = `${FIXED[meaning.key]} cannot be changed. Press another key, or Esc to keep the old one.`;
      return;
    }
    waiting = null;
    said.textContent = "";
    paint();
  }

  resetButton.addEventListener("click", () => {
    waiting = null;
    reset();
    said.textContent = "Every key is back where it was.";
  });
  onKeysChange(() => shown && paint());

  return {
    show() {
      shown = true;
      paint();
    },
    hide() {
      shown = false;
      waiting = null;
      said.textContent = "";
    },
    listening: () => waiting !== null,
    press,
  };
}
