// The name plates of the figures: HTML over the canvas, so the text stays upright and sharp at every camera
// angle. A plate hangs just under the front edge of its figure's base; the speaking figure's plate is raised over
// its head and marked (bright, with a beating sound mark); the current fighter's plate has a cream edge. Ported
// from the old board3d/labels.js. The same layer shows the board's errors (a model that did not load), never
// a picture.
//
//   makePlates(canvas) -> plates
//   plates.sync(id, snap)                    make or update the plate of a figure (its name and side)
//   plates.place(id, at)                     at: {foot, top, head} screen points ({x, y, ppu} | null),
//                                            outline: [points], slim, speaking, turn, opacity (index.js plateAt)
//   plates.settle()                          after every place of a frame: plates of figures that stand close
//                                            make room (plate-crowd.js), glide to a new place (plate-ease.js)
//                                            and, when they had to move away, are tied to their figure
//                                            (plate-ties.js)
//   plates.boxes() -> [{l, t, r, b}]         the plates shown this frame (the floating numbers keep off them)
//   plates.bodies() -> [{id, l, t, r, b}]    the bodies of the figures whose plates show (and the numbers)
//   plates.mark(id) -> {plate, byHead} | null   its plate this frame and whether a number may rise over its head (it
//                                            rises by the plate in a knot or when the head is hidden, numbers.js)
//   plates.remove(id), plates.error(text), plates.errors() -> [text], plates.frame(), plates.dispose()
// A plate hides only when its figure is off the canvas, too small to read (HIDE_UNDER), or when every place for
// it lies under a page part marked data-keep-clear (the play screen's zone title and initiative strip).

import { crowdPlates, spotBox } from "./plate-crowd.js";
import { bodyBox } from "./plate-spots.js";
import { makeEase, tieLine } from "./plate-ease.js";
import { makeTies } from "./plate-ties.js";

const SMALLEST = 9; // px, the font of a plate far away
const LARGEST = 13; // px, the font of a plate close by
const HIDE_UNDER = 14; // px per square: smaller than this, the plates hide (the speaking one never does)
const EDGE = 4; // px: a plate whose figure stands off the canvas (or within this of its edge) hides, so it never
// slides in under the zone title or the initiative strip at the top
const CLEAR = "[data-keep-clear]"; // page parts with no panel behind their text (the zone title, the initiative
// strip, the subtitle): a plate that would sit under one of them hides, so the two never read over each other
const FONT = '900 12px system-ui, -apple-system, "Segoe UI", sans-serif'; // as the name in .fig-plate (bolder)
const SPEAKING_FONT = 15; // px, as .fig-plate.speaking
const HOLD_MS = 700; // a plate that moved keeps its new place this long unless it is covered (calm in a glide)

const STYLE = `
.fig-layer { position: absolute; pointer-events: none; overflow: hidden; z-index: 2; }
.fig-plate { position: absolute; left: 0; top: 0; white-space: nowrap; color: #f6efe2;
  font: 600 12px/1.25 system-ui, -apple-system, "Segoe UI", sans-serif; padding: 1px 7px 2px;
  background: rgba(22, 17, 13, 0.8); border: 1px solid var(--side); border-radius: 5px; }
.fig-plate.turn { box-shadow: 0 0 0 2px #fff1c2; }
.fig-plate.speaking { background: rgba(8, 40, 46, 0.94); border: 2px solid #bffcff; color: #ffffff;
  font-size: 15px !important; padding: 3px 10px 3px 8px; box-shadow: 0 0 14px rgba(140, 248, 255, 0.75); }
.fig-plate .fig-wave { display: none; margin-right: 6px; vertical-align: -1px; }
.fig-plate.speaking .fig-wave { display: inline-block; }
.fig-wave i { display: inline-block; width: 3px; height: 11px; margin: 0 1px; background: #9ff8ff;
  border-radius: 2px; animation: fig-wave 0.65s ease-in-out infinite; transform-origin: 50% 100%; }
.fig-wave i:nth-child(2) { animation-delay: 0.15s; }
.fig-wave i:nth-child(3) { animation-delay: 0.3s; }
@keyframes fig-wave { 0%, 100% { transform: scaleY(0.35); } 50% { transform: scaleY(1); } }
.fig-plate.thinking .fig-wave i { width: 5px; height: 5px; border-radius: 50%; animation-name: fig-dot; }
@keyframes fig-dot { 0%, 60%, 100% { transform: translateY(0); opacity: 0.4; } 30% { transform: translateY(-4px); opacity: 1; } }
.fig-errors { position: absolute; left: 50%; top: 130px; transform: translateX(-50%); max-width: min(640px, 60%);
  padding: 6px 9px; border-radius: 5px; max-height: 30vh; overflow: hidden;
  background: #6a1010; color: #fff; font: 13px/1.35 ui-monospace, Menlo, monospace; white-space: pre-wrap; }
`;

function addStyle() {
  if (document.getElementById("fig-style")) return;
  const style = document.createElement("style");
  style.id = "fig-style";
  style.textContent = STYLE;
  document.head.appendChild(style);
}

const hex = (n) => `#${n.toString(16).padStart(6, "0")}`;

function plateOf(layer, id) {
  const plate = document.createElement("div");
  plate.className = "fig-plate";
  plate.dataset.id = id;
  plate.style.display = "none";
  plate.innerHTML = `<span class="fig-wave"><i></i><i></i><i></i></span><b></b>`;
  layer.appendChild(plate);
  return plate;
}

function onCanvas(point, size) {
  return point.x >= EDGE && point.y >= EDGE && point.x <= size.w - EDGE && point.y <= size.h - EDGE;
}

// A page part's rectangle: its box, or for data-keep-clear="text" only the box of its words (a subtitle is wide,
// its line may be short). A part that is see-through (a subtitle between lines) keeps nothing clear.
function rectOf(node) {
  const style = getComputedStyle(node);
  const parent = node.parentElement ? getComputedStyle(node.parentElement) : null;
  if (Number(style.opacity) === 0 || (parent && Number(parent.opacity) === 0)) return null;
  if (node.dataset.keepClear !== "text") return node.getBoundingClientRect();
  const range = document.createRange();
  range.selectNodeContents(node);
  return range.getBoundingClientRect();
}

// The rectangles of the page parts plates keep clear of, in the layer's pixels (read once a frame).
function clearRects(layer) {
  const base = layer.getBoundingClientRect();
  return [...document.querySelectorAll(CLEAR)]
    .map(rectOf)
    .filter((r) => r && r.width > 0 && r.height > 0)
    .map((r) => ({
      l: r.left - base.left,
      t: r.top - base.top,
      r: r.right - base.left,
      b: r.bottom - base.top,
    }));
}

function fontOf(at) {
  const ppu = (at.foot || at.top).ppu || HIDE_UNDER;
  return Math.min(LARGEST, Math.max(SMALLEST, ppu * 0.2));
}

// Whether the plate may show at all this frame: near enough to read (or speaking), seen, and its figure on the
// canvas: its base front, its head, or a point of its outline (seen close and from high, the head of a front
// figure projects under the bottom edge while its back is still on the canvas).
export function plateShown(at, size) {
  const point = at.speaking ? at.top : at.foot;
  const near = !!point && (at.speaking || point.ppu >= HIDE_UNDER);
  const points = [at.foot, at.top, at.head, ...(at.outline || [])];
  const seen = points.some((p) => p && onCanvas(p, size));
  return near && at.opacity > 0 && seen;
}

// The width of a name in px at 12 px, measured once (a canvas measures text without a layout of the page).
const widths = new Map();
let measurer = null;
function textWidth(name) {
  if (!widths.has(name)) {
    measurer = measurer || document.createElement("canvas").getContext("2d");
    measurer.font = FONT;
    widths.set(name, measurer.measureText(name).width);
  }
  return widths.get(name);
}

// The plate's size for plate-crowd.js, as the CSS of .fig-plate draws it (padding, border, the sound mark).
function crowdItem(id, plate, at) {
  const text = textWidth(plate.textContent);
  const font = at.speaking ? SPEAKING_FONT : fontOf(at);
  const width = at.speaking ? (text * font) / 12 + 43 : (text * font) / 12 + 16;
  const height = at.speaking ? font * 1.25 + 10 : font * 1.25 + 5;
  const foot = at.foot || { ...at.top, ppu: at.top.ppu || HIDE_UNDER }; // a speaker whose feet are off the canvas
  const { top, head, slim, speaking, turn } = at;
  return { id, foot, top, head, slim, width, height, speaking, turn };
}

function showPlate(plate, at, box, raised) {
  plate.style.display = "";
  plate.classList.toggle("speaking", !!at.speaking);
  plate.classList.toggle("thinking", !!at.thinking); // typing dots while the DM answers it (ui/thinking.js)
  plate.classList.toggle("turn", !!at.turn);
  plate.style.fontSize = `${fontOf(at).toFixed(1)}px`;
  plate.style.opacity = String(at.opacity);
  const x = (box.l + box.r) / 2;
  const y = raised ? box.b : box.t;
  const lift = raised ? "translate(-50%, -100%)" : "translate(-50%, 0)";
  plate.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) ${lift}`;
  plate.style.zIndex = at.speaking ? "3" : "1";
}

// The thin line from a plate that had to move away to its figure, in its side's colour (plate-ties.js).
function drawTie(ties, id, { plate, at, box, spot }) {
  const colour = plate.style.getPropertyValue("--side");
  const line = spot.tied ? tieLine(box, spot.anchor) : null;
  ties.show(id, line && { ...line, covered: spot.covered }, colour, at.opacity);
}

// The plates that moved a moment ago: they keep their new place unless it is covered.
function heldNow(movedAt, now) {
  return new Set([...movedAt].filter(([, at]) => now - at < HOLD_MS).map(([id]) => id));
}

// The plates' places each frame: those that may show (place), then all at once (settle).
function makeSettler(canvas, layer, plates) {
  const placed = new Map(); // id -> at, this frame's plates that may show
  const before = new Map(); // id -> the place each plate had last frame (plate-crowd.js keys)
  const movedAt = new Map(); // id -> when its plate last changed place
  let bodies = []; // this frame's figure bodies on the screen, {id, l, t, r, b}
  const marks = new Map(); // id -> {plate: box, byHead} this frame (numbers.js numberAnchor)
  const ease = makeEase();
  const ties = makeTies(layer);
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;

  function drawPlate(id, at, item, spot) {
    const plate = plates.get(id);
    const now = performance.now();
    const box = ease.boxAt(id, spot.key, now, (key) => spotBox(item, key), still);
    if (before.has(id) && before.get(id) !== spot.key) movedAt.set(id, now);
    before.set(id, spot.key);
    if (!box) {
      plate.style.display = "none";
      ties.hide(id);
      return;
    }
    showPlate(plate, at, box, spot.where === "above");
    plate.dataset.place = spot.key; // for a look from the console and the dev page
    marks.set(id, { plate: box, byHead: spot.byHead });
    drawTie(ties, id, { plate, at, box, spot });
  }

  function forget(id) {
    placed.delete(id);
    before.delete(id);
    movedAt.delete(id);
    ease.forget(id);
  }

  function hide(id) {
    plates.get(id).style.display = "none";
    ties.hide(id);
    forget(id);
  }

  // This frame's place of each plate: where plate-crowd.js puts it, eased from where it was.
  function settle(rects, bounds) {
    const items = new Map([...placed].map(([id, at]) => [id, crowdItem(id, plates.get(id), at)]));
    const held = heldNow(movedAt, performance.now());
    const spots = crowdPlates([...items.values()], { before, held, bounds, blocked: rects });
    marks.clear();
    bodies = [...items].map(([id, item]) => ({ id, ...bodyBox(item) }));
    for (const [id, at] of placed) drawPlate(id, at, items.get(id), spots.get(id));
    placed.clear();
  }

  function place(id, at, bounds) {
    if (plateShown(at, bounds)) placed.set(id, at);
    else hide(id);
  }

  function remove(id) {
    forget(id);
    ties.remove(id);
  }

  const boxes = () => [...marks.values()].map((m) => m.plate);
  return { place, settle, remove, boxes, bodies: () => [...bodies], mark: (id) => marks.get(id) || null };
}

const CLEAR_EVERY_MS = 150; // keep-clear DOM query cadence: avoids 60fps layout thrash

function watchBox(canvas, layer) {
  const box = { w: 0, h: 0 };
  const measure = () => {
    const w = canvas.clientWidth || 0;
    const h = canvas.clientHeight || 0;
    box.w = w;
    box.h = h;
    layer.style.left = `${canvas.offsetLeft}px`;
    layer.style.top = `${canvas.offsetTop}px`;
    layer.style.width = `${w}px`;
    layer.style.height = `${h}px`;
  };
  measure();
  let observer = null;
  if (typeof ResizeObserver === "function" && canvas.parentElement) {
    observer = new ResizeObserver(measure);
    observer.observe(canvas.parentElement);
  }
  globalThis.addEventListener?.("resize", measure);
  return {
    box,
    measure,
    dispose() {
      observer?.disconnect();
      globalThis.removeEventListener?.("resize", measure);
    },
  };
}

export function makePlates(canvas) {
  addStyle();
  const layer = document.createElement("div");
  layer.className = "fig-layer";
  canvas.parentElement.appendChild(layer);
  const plates = new Map();
  const errors = [];
  const settler = makeSettler(canvas, layer, plates);
  const sized = watchBox(canvas, layer);
  let rects = [];
  let lastClear = -Infinity;
  let errorBox = null;

  function sync(id, snap) {
    if (!plates.has(id)) plates.set(id, plateOf(layer, id));
    const plate = plates.get(id);
    plate.querySelector("b").textContent = snap.name;
    plate.style.setProperty("--side", hex(snap.colour));
  }

  function frame() {
    if (!sized.box.w || !sized.box.h) sized.measure();
    const now = performance.now();
    if (now - lastClear >= CLEAR_EVERY_MS) {
      lastClear = now;
      rects = clearRects(layer);
    }
  }

  function error(text) {
    if (errors.includes(text)) return; // a figure tried again on the next snapshot says the same once
    errors.push(text);
    if (!errorBox) {
      errorBox = document.createElement("div");
      errorBox.className = "fig-errors";
      layer.appendChild(errorBox);
    }
    errorBox.textContent = errors.join("\n");
  }

  return {
    sync,
    frame,
    error,
    errors: () => [...errors],
    place(id, at) {
      if (plates.has(id)) settler.place(id, at, sized.box);
    },
    settle: () => settler.settle(rects, sized.box),
    boxes: settler.boxes,
    bodies: settler.bodies,
    mark: settler.mark,
    remove(id) {
      plates.get(id)?.remove();
      plates.delete(id);
      settler.remove(id);
    },
    dispose() {
      sized.dispose();
      layer.remove();
    },
  };
}
