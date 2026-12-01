// A small question at the pointer with Go / Stay ("Go down the old well? The whole party goes."). Enter says
// yes, Escape or a click elsewhere says no. A question that came from a button stands under that button, or above
// it when there is no room under it, never on it (menu critic: "This ends the game in play for everybody." hid the
// "Play this story" it came from).
//
//   confirmAt(text, {x, y, clear?: {top, bottom}}) -> Promise<boolean>
//   placeOf(at, {width, height}, {width, height}) -> {x, y}   the question's top left corner in the window

import { byId, make, clear } from "./dom.js";

const WIDTH = 300;
const EDGE = 12;
const GAP = 14;

function within(value, low, high) {
  return Math.max(low, Math.min(high, value));
}

function topOf(at, size, view) {
  const lowest = view.height - size.height - EDGE;
  const below = Math.max(at.y, at.clear ? at.clear.bottom : at.y) + GAP;
  if (!at.clear || below <= lowest) return within(below, EDGE, lowest);
  return within(at.clear.top - size.height - GAP, EDGE, lowest);
}

export function placeOf(at, size, view) {
  const x = within(at.x - size.width / 2, EDGE, view.width - size.width - EDGE);
  return { x, y: topOf(at, size, view) };
}

function place(root, at) {
  const size = { width: WIDTH, height: root.offsetHeight || 96 };
  const spot = placeOf(at, size, { width: innerWidth, height: innerHeight });
  root.style.left = `${spot.x}px`;
  root.style.top = `${spot.y}px`;
}

let activeFinish = null;

export function confirmAt(text, at) {
  if (activeFinish) activeFinish(false);
  const root = byId("confirm");
  return new Promise((resolve) => {
    const yes = make("button", { className: "gold", text: "Go" });
    const no = make("button", { className: "plain", text: "Stay" });
    yes.dataset.sfx = "confirm";
    no.dataset.sfx = "close";
    let done = false;
    const finish = (answer) => {
      if (done) return;
      done = true;
      if (activeFinish === finish) activeFinish = null;
      root.hidden = true;
      removeEventListener("keydown", onKey, true);
      removeEventListener("pointerdown", onAway, true);
      resolve(answer);
    };
    activeFinish = finish;
    const onKey = (event) => {
      if (event.key === "Escape") {
        event.preventDefault?.();
        event.stopImmediatePropagation?.();
        finish(false);
        return;
      }
      if (event.key === "Enter") {
        event.preventDefault?.();
        event.stopImmediatePropagation?.();
        finish(true);
        return;
      }
      event.stopPropagation?.();
    };
    const onAway = (event) => {
      if (!root.contains(event.target)) finish(false);
    };
    yes.addEventListener("click", () => finish(true));
    no.addEventListener("click", () => finish(false));
    clear(root);
    root.append(make("div", { text }), make("div", { className: "buttons" }, [no, yes]));
    root.hidden = false;
    place(root, at); // shown first, so its height is known
    addEventListener("keydown", onKey, true);
    addEventListener("pointerdown", onAway, true);
    yes.focus();
  });
}
