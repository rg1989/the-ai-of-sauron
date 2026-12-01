// The small number that floats up from over a figure's head and fades: "-N" in red for a hit, "+N" in green for a
// heal. One module for both, so damage and healing read the same way. HTML over the canvas like the name plates
// (labels.js), so it stays upright and sharp at play distance and close up; it follows its figure while it rises.
//
//   numberText(kind, amount) -> "+7" | "-4" | ""      kind "heal" | "hit"; nothing for 0 or no amount; kind "word":
//                                                      amount is the words themselves (a feature's name, in gold)
//   numberAt(part) -> {rise, opacity, scale}           part 0..1 of NUMBER_MS; rise in px over the head
//   numberFont(ppu) -> px                              the size of the number, from the pixels per square there
//   riseScale(ppu) -> 0.35..1                          how much of its rise a number makes there
//   numberSide(ppu) -> px                              how far right of the head it rises: off the column of name
//                                                      plates over it (a figure behind has its plate there)
//   numberAnchor(top, mark) -> {x, y, ppu}               where it rises from: over the head, or beside the plate
//                                                      when the head is hidden (labels.js mark)
//   riseFrom(one, top, {mark}) -> {x, y, ppu}            the anchor of one number, chosen as it begins and kept
//   numberLane(top, text, plates, bodies) -> {dx, box}   where the number rises clear of the name plates and,
//                                                      when it can, of the other figures' bodies (a "-2" over a
//                                                      neighbour reads as the neighbour's): dx from the head to its
//                                                      left edge (right of the head when free, else left, else
//                                                      further out); box: its whole rise
//   NUMBER_MS
//   makeNumbers(canvas) -> {pop(id, kind, amount, t), frame(t, topOf, {plates, bodies, mark}), dispose()}
//     topOf(id) -> {x, y, ppu} | null: the screen point over the figure's head this frame, as it ducks (screen.js
//     liveTop); plates: [{l, t, r, b}] the name plates shown this frame (labels.js boxes); bodies: [{id, l, t, r,
//     b, lean, y0}] the figures' bodies, which lean (labels.js bodies, plate-boxes.js); mark(id): its plate and whether a number may rise over its head (labels.js
//     mark); a number keeps the lane and the anchor it took

import { overlaps } from "./plate-boxes.js";

export const NUMBER_MS = 1500;
const RISE_PX = 46;
const COLOURS = { heal: "#7dff8a", hit: "#ff6a55", word: "#ffd86a" };

const STYLE = `
.fig-numbers { position: absolute; pointer-events: none; overflow: hidden; z-index: 3; }
.fig-number { position: absolute; left: 0; top: 0; white-space: nowrap; font: 800 17px/1 system-ui, -apple-system,
  "Segoe UI", sans-serif; letter-spacing: 0.02em; color: var(--tint);
  text-shadow: 0 1px 0 #10140c, 0 0 3px #10140c, 0 0 8px rgba(0, 0, 0, 0.8); }
`;

export function numberText(kind, amount) {
  if (kind === "word") return amount ? String(amount) : "";
  const n = Math.round(Number(amount));
  if (!Number.isFinite(n) || n <= 0) return "";
  return kind === "heal" ? `+${n}` : `-${n}`;
}

// px: a little larger close up, never too small to read far off
export function numberFont(ppu) {
  return Math.max(15, Math.min(24, (Number(ppu) || 0) * 0.3));
}

// A figure far off is small: its number rises less, so it stays by that figure.
export function riseScale(ppu) {
  return Math.max(0.35, Math.min(1, (Number(ppu) || 0) / 45));
}

export function numberSide(ppu) {
  return Math.max(14, Math.min(34, (Number(ppu) || 0) * 0.42));
}

const LANE_STEP = 34; // px further out each time both sides are taken
const LANE_GAP = 4; // px between a name plate and a number rising beside it

function laneBox(top, dx, text) {
  const font = numberFont(top.ppu);
  const rise = RISE_PX * riseScale(top.ppu);
  const l = top.x + dx;
  return { l, r: l + text.length * font * 0.62, t: top.y + 4 - rise - font, b: top.y + 4 };
}

// Where a number rises from: over the head of a figure alone, else (in a knot, or its head hidden) right beside
// its name plate (a "-2" over a head in a knot, or at the place of a hidden head, reads as a neighbour's).
//   mark: {plate: {l, t, r, b} | null, byHead} | null   labels.js mark(id)
export function numberAnchor(top, mark) {
  if (!top || !mark || mark.byHead || !mark.plate) return top;
  return { x: mark.plate.r + LANE_GAP - numberSide(top.ppu), y: mark.plate.b - 4, ppu: top.ppu };
}

// The first lane clear of the plates and the other figures' bodies, else clear of the plates alone.
export function numberLane(top, text, plates, bodies = []) {
  const side = numberSide(top.ppu);
  const width = text.length * numberFont(top.ppu) * 0.62;
  const tries = [0, 1, 2].flatMap((k) => [side + k * LANE_STEP, -side - width - k * LANE_STEP]);
  const clearOf = (boxes) => (d) => !boxes.some((p) => overlaps(laneBox(top, d, text), p));
  const dx = tries.find(clearOf([...plates, ...bodies])) ?? tries.find(clearOf(plates)) ?? tries[0];
  return { dx, box: laneBox(top, dx, text) };
}

const eased = (x) => 1 - Math.pow(1 - x, 2.4);

export function numberAt(part) {
  const p = Math.max(0, Math.min(1, part));
  const opacity = p < 0.12 ? p / 0.12 : p > 0.65 ? 1 - (p - 0.65) / 0.35 : 1;
  const scale = p < 0.12 ? 0.7 + (0.3 * p) / 0.12 : 1;
  return { rise: RISE_PX * eased(p), opacity, scale };
}

function addStyle() {
  if (document.getElementById("fig-number-style")) return;
  const style = document.createElement("style");
  style.id = "fig-number-style";
  style.textContent = STYLE;
  document.head.appendChild(style);
}

function fitLayer(layer, canvas) {
  layer.style.left = `${canvas.offsetLeft}px`;
  layer.style.top = `${canvas.offsetTop}px`;
  layer.style.width = `${canvas.clientWidth}px`;
  layer.style.height = `${canvas.clientHeight}px`;
}

// Where this number rises from: over the head, or by the plate when the head was hidden as it began (kept for
// its whole rise, so it never jumps from one to the other).
export function riseFrom(one, top, around) {
  const mark = around.mark ? around.mark(one.id) : null;
  if (one.byPlate === undefined) one.byPlate = Boolean(mark && !mark.byHead && mark.plate);
  if (!one.byPlate || !mark?.plate) return top;
  return numberAnchor(top, { plate: mark.plate, byHead: false });
}

function placeNumber(one, t, head, around) {
  const part = (t - one.start) / NUMBER_MS;
  if (part >= 1) return false;
  if (!head) {
    one.node.style.display = "none";
    return true;
  }
  const top = riseFrom(one, head, around);
  const look = numberAt(part);
  const y = top.y + 4 - look.rise * riseScale(top.ppu);
  if (one.dx === undefined) {
    const others = (around.bodies || []).filter((b) => b.id !== one.id);
    one.dx = numberLane(top, one.node.textContent, around.plates || [], others).dx;
  }
  const x = top.x + one.dx;
  one.node.style.display = "";
  one.node.style.fontSize = `${numberFont(top.ppu).toFixed(1)}px`;
  one.node.style.opacity = look.opacity.toFixed(3);
  one.node.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) translate(0, -100%) scale(${look.scale.toFixed(3)})`;
  return true;
}

export function makeNumbers(canvas) {
  addStyle();
  const layer = document.createElement("div");
  layer.className = "fig-numbers";
  canvas.parentElement.appendChild(layer);
  const shown = [];
  const fit = () => fitLayer(layer, canvas);
  fit();
  let observer = null;
  if (typeof ResizeObserver === "function" && canvas.parentElement) {
    observer = new ResizeObserver(fit);
    observer.observe(canvas.parentElement);
  }
  globalThis.addEventListener?.("resize", fit);

  function pop(id, kind, amount, t) {
    const text = numberText(kind, amount);
    if (!text) return;
    if (!shown.length) fit();
    const node = document.createElement("div");
    node.className = `fig-number ${kind}`;
    node.textContent = text;
    node.style.setProperty("--tint", COLOURS[kind] || COLOURS.hit);
    node.style.display = "none";
    layer.appendChild(node);
    shown.push({ id, node, start: t });
  }

  function frame(t, topOf, around = {}) {
    if (!shown.length) return;
    for (let i = shown.length - 1; i >= 0; i--) {
      if (placeNumber(shown[i], t, topOf(shown[i].id), around)) continue;
      shown[i].node.remove();
      shown.splice(i, 1);
    }
  }

  function dispose() {
    observer?.disconnect();
    globalThis.removeEventListener?.("resize", fit);
    layer.remove();
  }

  return { pop, frame, dispose };
}
