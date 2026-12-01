// The speech bubbles of a chat (cue-chat.js): a small white comic bubble with one written line in it over a
// figure's head, popping in, its words coming in one by one (chat-bubbles.js wordsShown), then fading. HTML over
// the canvas like the floating numbers (numbers.js), so it stays upright and sharp. The words are laid out whole
// from the start (the ones still to come are hidden), so the bubble does not grow while they come in.
//
//   bubbleAt(part) -> {opacity, scale}      part 0..1 of its time
//   makeBubbles(canvas) -> {say(id, text, at, ms), frame(t, topOf), dispose()}
//     topOf(id) -> {x, y, ppu} | null: the screen point over its head this frame

import { wordsOf, wordsShown } from "./chat-bubbles.js";

const LIFT = 10; // px over the head

const STYLE = `
.fig-bubbles { position: absolute; pointer-events: none; overflow: hidden; z-index: 3; }
.fig-bubble { position: absolute; left: 0; top: 0; width: max-content; max-width: 210px; white-space: normal;
  color: #2a2118; background: #fffaf0; text-align: left;
  font: 700 14px/1.25 system-ui, -apple-system, "Segoe UI", "DejaVu Sans", sans-serif; padding: 6px 10px 7px;
  border: 2px solid #2a2118; border-radius: 12px; box-shadow: 0 2px 6px rgba(0, 0, 0, 0.35); }
.fig-bubble .later { visibility: hidden; }
.fig-bubble::after { content: ""; position: absolute; left: 10px; bottom: -8px; border: 7px solid transparent;
  border-top-color: #2a2118; border-bottom: 0; }
`;

export function bubbleAt(part) {
  const p = Math.max(0, Math.min(1, part));
  const opacity = p < 0.1 ? p / 0.1 : p > 0.8 ? (1 - p) / 0.2 : 1;
  const scale = p < 0.12 ? 0.6 + (0.4 * p) / 0.12 : 1;
  return { opacity, scale };
}

function addStyle() {
  if (document.getElementById("fig-bubble-style")) return;
  const style = document.createElement("style");
  style.id = "fig-bubble-style";
  style.textContent = STYLE;
  document.head.appendChild(style);
}

function fitLayer(layer, canvas) {
  layer.style.left = `${canvas.offsetLeft}px`;
  layer.style.top = `${canvas.offsetTop}px`;
  layer.style.width = `${canvas.clientWidth}px`;
  layer.style.height = `${canvas.clientHeight}px`;
}

// false once it is over
function place(one, t, head) {
  const part = (t - one.start) / one.ms;
  if (part >= 1) return false;
  if (part < 0 || !head) {
    one.node.style.display = "none";
    return true;
  }
  const look = bubbleAt(part);
  showWords(one, wordsShown(one.text, part));
  one.node.style.display = "";
  one.node.style.opacity = look.opacity.toFixed(3);
  const x = head.x.toFixed(1);
  const y = (head.y - LIFT).toFixed(1);
  one.node.style.transform = `translate(${x}px, ${y}px) translate(-12px, -100%) scale(${look.scale.toFixed(3)})`;
  return true;
}

function wordNodes(node, text) {
  return wordsOf(text).map((word, i) => {
    const span = document.createElement("span");
    span.textContent = i ? ` ${word}` : word;
    node.appendChild(span);
    return span;
  });
}

function showWords(one, count) {
  if (one.count === count) return;
  one.count = count;
  one.words.forEach((span, i) => span.classList.toggle("later", i >= count));
}

export function makeBubbles(canvas) {
  addStyle();
  const layer = document.createElement("div");
  layer.className = "fig-bubbles";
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

  function say(id, text, at, ms) {
    if (!shown.length) fit();
    const node = document.createElement("div");
    node.className = "fig-bubble";
    node.style.display = "none";
    const words = wordNodes(node, text);
    layer.appendChild(node);
    shown.push({ id, node, text, words, count: -1, start: at, ms });
  }

  function frame(t, topOf) {
    if (!shown.length) return;
    for (let i = shown.length - 1; i >= 0; i--) {
      if (place(shown[i], t, topOf(shown[i].id))) continue;
      shown[i].node.remove();
      shown.splice(i, 1);
    }
  }

  function dispose() {
    observer?.disconnect();
    globalThis.removeEventListener?.("resize", fit);
    layer.remove();
  }

  return { say, frame, dispose };
}
