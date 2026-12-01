// The name label under the pointer: what the thing under it is called and, in smaller type, what a click does
// (ui/hover-text.js), with the icon of that action; the pointer itself becomes the action's cursor (ui/cursors.js:
// a sword over a foe I can attack, a speech bubble over someone to talk to, footsteps over ground I can walk to, a
// barred circle where a click does nothing). One small label near the pointer, nothing over the board otherwise
// (over the ground: the cursor only); it hides while a drag moves the view and when the pointer leaves the board.
// The thing itself lights up on the board (the figures' or the board's hover).
//
//   makeHoverLabel(canvas, {tip, find(px, py) -> found | null, text(found) -> {name, hint, action} | null})
//     -> {refresh(), dispose()}   tip: the label element (#hoverTip, children .name, .hint, .feels (how a person
//     feels about the party), .marks (the spells on a figure), .watch (a hostile's "Hold Shift: what it sees") and an img.act, each when the page has one);
//     find(null) clears what is lit
//   placeTip(at, size, box, clear = []) -> {x, y} | null   beside the pointer, inside the window, off the page parts
//     marked data-keep-clear (the subtitle's words, the strip, the zone title); null when there is no such room
//   stillLabel(movedKey, nowKey) -> whether a label still shows: only for the thing the pointer was moved onto. A
//     thing that slides under a still pointer (the camera or a figure moved) gets the cursor, no label (play-2)

import { cursorOf, iconOf } from "./cursors.js";
import { playClock } from "../play/clock.js";

const RIGHT = 24; // px right of the pointer
const OFFSET = 20; // px above the pointer (below it when there is no room): a figure's plate hangs at its feet
const RECHECK_MS = 300; // a view moved by the keys under a still pointer: look again this often
const MODALS = ["levelUp", "confirm", "watchGate", "gamemenu", "settings", "heroWindow"];

function covered() {
  const doc = globalThis.document;
  if (!doc) return false;
  const view = doc.body?.dataset?.view;
  if (view && view !== "play") return true;
  if (typeof doc.getElementById !== "function") return false;
  return MODALS.some((id) => {
    const node = doc.getElementById(id);
    return Boolean(node && !node.hidden);
  });
}

function overlaps(a, b) {
  return a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
}

export function placeTip(at, size, box, clear = []) {
  const x = Math.max(8, Math.min(at.x + RIGHT, box.w - size.w - 8));
  const above = at.y - OFFSET - size.h;
  const below = at.y + OFFSET;
  const tries = above < 8 ? [below] : [above, below];
  for (const y of tries) {
    const spot = { x, y: Math.max(8, Math.min(y, box.h - size.h - 8)) };
    if (!clear.some((rect) => overlaps({ ...spot, ...size }, rect))) return spot;
  }
  return null;
}

export function stillLabel(movedKey, nowKey) {
  return movedKey !== null && movedKey === nowKey;
}

function keyOf(found) {
  return found ? `${found.kind}:${found.id || (found.cell || []).join(",")}` : null;
}

// The rectangles of the page parts a label keeps off (as the figures' plates do: board/figures/labels.js).
function clearRects() {
  const rects = [];
  for (const node of document.querySelectorAll("[data-keep-clear]")) {
    if (node.closest("[hidden]") || !node.textContent.trim()) continue;
    const r = node.getBoundingClientRect();
    if (r.width && r.height) rects.push({ x: r.left, y: r.top, w: r.width, h: r.height });
  }
  return rects;
}

function showIcon(iconEl, shown) {
  if (!iconEl) return;
  const icon = iconOf(shown.action);
  iconEl.hidden = !icon || !shown.hint;
  if (icon && iconEl.getAttribute("src") !== icon) iconEl.setAttribute("src", icon);
}

function smallLine(node, text) {
  if (!node) return;
  node.textContent = text || "";
  node.hidden = !text;
}

export function cursorFor(shown) {
  if (!shown) return "";
  if (shown.action) return cursorOf(shown.action);
  return shown.hint ? "pointer" : "";
}

// Puts the label beside the pointer `at` (CSS px of the canvas); false when it has no room off the keep-clear parts.
function position(tip, canvas, at) {
  const rect = canvas.getBoundingClientRect();
  const spot = placeTip(
    { x: at.x + rect.left, y: at.y + rect.top },
    { w: tip.offsetWidth, h: tip.offsetHeight },
    { w: innerWidth, h: innerHeight },
    clearRects(),
  );
  if (spot) tip.style.transform = `translate(${spot.x}px, ${spot.y}px)`;
  return Boolean(spot);
}

function tipParts(tip) {
  return {
    nameEl: tip.querySelector(".name"),
    hintEl: tip.querySelector(".hint"),
    iconEl: tip.querySelector("img.act"),
    feelsEl: tip.querySelector(".feels"),
    marksEl: tip.querySelector(".marks"),
    watchEl: tip.querySelector(".watch"),
  };
}

function paintTip(tip, parts, canvas, at, shown, labelled) {
  canvas.style.cursor = cursorFor(shown);
  tip.hidden = !shown || !shown.name || !labelled;
  if (tip.hidden) return;
  showIcon(parts.iconEl, shown);
  parts.nameEl.textContent = shown.name;
  parts.hintEl.textContent = shown.hint || "";
  parts.hintEl.hidden = !shown.hint;
  smallLine(parts.feelsEl, shown.feels);
  smallLine(parts.marksEl, shown.marks);
  smallLine(parts.watchEl, shown.watch);
  tip.hidden = !position(tip, canvas, at);
}

export function makeHoverLabel(canvas, { tip, find, text }) {
  const parts = tipParts(tip);
  let at = null; // the pointer over the canvas (CSS px of the canvas), or null
  let pending = false;
  let movedKey = null; // what the pointer was last moved onto

  const show = (shown, labelled = true) => paintTip(tip, parts, canvas, at, shown, labelled);

  function look(fromMove = false) {
    pending = false;
    if (!at || covered()) {
      if (covered()) {
        movedKey = null;
        find(null);
      }
      return show(null);
    }
    const found = find(at.x, at.y);
    if (fromMove) movedKey = keyOf(found);
    show(text(found), stillLabel(movedKey, keyOf(found)));
  }

  function moved(event) {
    if (event.buttons || covered()) {
      at = null; // a drag moves the view or a modal covers the board: no label meanwhile
      if (covered()) find(null);
      return show(null);
    }
    const rect = canvas.getBoundingClientRect();
    at = { x: event.clientX - rect.left, y: event.clientY - rect.top };
    if (!pending) {
      pending = true;
      requestAnimationFrame(() => look(true));
    }
  }

  function left() {
    at = null;
    movedKey = null;
    find(null);
    show(null);
  }

  canvas.addEventListener("pointermove", moved);
  canvas.addEventListener("pointerleave", left);
  const again = setInterval(() => at && !playClock.held() && !covered() && look(), RECHECK_MS);
  return {
    refresh: () => at && look(),
    dispose() {
      clearInterval(again);
      canvas.removeEventListener("pointermove", moved);
      canvas.removeEventListener("pointerleave", left);
    },
  };
}
