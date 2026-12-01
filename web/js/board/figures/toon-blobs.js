// The round pictures of the 2D cartoon (toon-plan.js STRIPS), drawn on a canvas: a pow's comic impact star, a
// splat's blot and its drops (red blood, or a pie's cream and filling), a puff of dust in round lobes. Each draws
// one frame of its strip in a square of `s` px whose top left is the canvas origin.
//
//   BLOBS[name](ctx, s, i, n, paint)    paint: "blood" | "pie" (a splat and a drop)

import { INK, inked, star } from "./toon-strokes.js";

const PAINTS = {
  blood: { dark: "#a3161a", light: "#e23a2e", shine: "#ffd9cf", ink: "#3a0a0a" },
  pie: { dark: "#e8c77e", light: "#fff3cf", shine: "#ffffff", ink: "#5a3a1a", fill: "#8a1f3a" },
};
const DUST = { dark: "#b9a07c", light: "#efe3c8", ink: "#5a4632" };
const POW = { outer: "#ffd23f", inner: "#ff5a2a", core: "#fff4c2" };

// A fixed wobble per index, so every frame of a strip draws the same shape.
const wobble = (k) => 0.5 + 0.5 * Math.sin(k * 12.9898 + 4.1);

function burst(ctx, x, y, r, inner, spikes) {
  ctx.beginPath();
  for (let k = 0; k < spikes * 2; k++) {
    const a = (k / (spikes * 2)) * Math.PI * 2 - Math.PI / 2 + 0.08;
    const rr = k % 2 ? r * inner : r * (0.82 + 0.18 * wobble(k));
    ctx.lineTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr);
  }
  ctx.closePath();
}

// Short ink strokes round the star: the force of the blow.
function rays(ctx, s, r) {
  ctx.strokeStyle = INK;
  ctx.lineCap = "round";
  ctx.lineWidth = s * 0.018;
  for (let k = 0; k < 8; k++) {
    const a = (k / 8) * Math.PI * 2 + 0.3;
    ctx.beginPath();
    ctx.moveTo(s / 2 + Math.cos(a) * r * 1.08, s / 2 + Math.sin(a) * r * 1.08);
    ctx.lineTo(s / 2 + Math.cos(a) * r * 1.3, s / 2 + Math.sin(a) * r * 1.3);
    ctx.stroke();
  }
}

function pow(ctx, s, i) {
  const grow = [0.55, 0.95, 1, 1, 0.97, 0.9][i];
  const core = [0.55, 0.62, 0.58, 0.48, 0.34, 0.2][i];
  const r = s * 0.4 * grow;
  if (i >= 1 && i <= 3) rays(ctx, s, r);
  burst(ctx, s / 2, s / 2, r, 0.62, 11);
  inked(ctx, s, POW.outer, 0.035);
  burst(ctx, s / 2, s / 2, r * core, 0.6, 9);
  ctx.fillStyle = POW.inner;
  ctx.fill();
  star(ctx, s, s * 0.44, s * 0.42, r * core * 0.35, 4);
  ctx.fillStyle = POW.core;
  ctx.fill();
}

function blot(ctx, x, y, r, lobes) {
  ctx.beginPath();
  for (let k = 0; k <= lobes; k++) {
    const a = (k / lobes) * Math.PI * 2;
    const rr = r * (0.78 + 0.34 * wobble(k % lobes));
    const mid = a - Math.PI / lobes;
    const px = x + Math.cos(a) * rr;
    const py = y + Math.sin(a) * rr;
    if (k === 0) ctx.moveTo(px, py);
    else ctx.quadraticCurveTo(x + Math.cos(mid) * r * 1.25, y + Math.sin(mid) * r * 1.25, px, py);
  }
  ctx.closePath();
}

function splat(ctx, s, i, n, paint = "blood") {
  const p = PAINTS[paint];
  const grow = [0.45, 0.95, 1.06, 1, 0.94, 0.86][i];
  const out = [1.1, 1.3, 1.55, 1.75, 1.9, 2.0][i];
  const r = s * 0.26 * grow;
  for (let k = 0; k < 5; k++) {
    const a = k * 1.3 + 0.4;
    const d = r * out * (0.9 + 0.3 * wobble(k + 9));
    ctx.beginPath();
    ctx.arc(
      s / 2 + Math.cos(a) * d,
      s / 2 + Math.sin(a) * d,
      r * (0.13 + 0.08 * wobble(k + 3)),
      0,
      Math.PI * 2,
    );
    inkedIn(ctx, s, p.dark, p.ink);
  }
  blot(ctx, s / 2, s / 2, r, 8);
  inkedIn(ctx, s, p.dark, p.ink);
  blot(ctx, s * 0.47, s * 0.46, r * 0.62, 7);
  ctx.fillStyle = paint === "pie" ? p.fill : p.light;
  ctx.fill();
  ctx.beginPath();
  ctx.ellipse(s * 0.42, s * 0.4, r * 0.16, r * 0.1, -0.6, 0, Math.PI * 2);
  ctx.fillStyle = p.shine;
  ctx.fill();
}

function inkedIn(ctx, s, fill, ink) {
  ctx.fillStyle = fill;
  ctx.fill();
  ctx.lineWidth = s * 0.03;
  ctx.lineJoin = "round";
  ctx.strokeStyle = ink;
  ctx.stroke();
}

// One drop pointing along +x: its round end behind, its tip ahead.
function drop(ctx, s, _i, _n, paint = "blood") {
  const p = PAINTS[paint];
  ctx.beginPath();
  ctx.arc(s * 0.4, s * 0.5, s * 0.2, Math.PI * 0.5, Math.PI * 1.5);
  ctx.quadraticCurveTo(s * 0.72, s * 0.32, s * 0.92, s * 0.5);
  ctx.quadraticCurveTo(s * 0.72, s * 0.68, s * 0.4, s * 0.7);
  inkedIn(ctx, s, paint === "pie" ? p.dark : p.light, p.ink);
  ctx.beginPath();
  ctx.ellipse(s * 0.36, s * 0.42, s * 0.06, s * 0.035, 0, 0, Math.PI * 2);
  ctx.fillStyle = p.shine;
  ctx.fill();
}

const LOBES = [
  [0, 0, 0.2],
  [-1, -0.2, 0.15],
  [1, -0.15, 0.16],
  [-0.6, 0.7, 0.14],
  [0.7, 0.65, 0.13],
  [0.1, -1, 0.13],
  [-1.3, 0.5, 0.1],
];

function lobesAt(s, i) {
  const grow = [0.45, 0.8, 1, 1.05, 1.05, 1, 0.9, 0.75][i];
  const spread = [0.09, 0.12, 0.15, 0.18, 0.22, 0.26, 0.3, 0.33][i];
  const shrink = [1, 1, 1, 0.95, 0.85, 0.7, 0.55, 0.4][i];
  return LOBES.map(([dx, dy, r], k) => ({
    x: s / 2 + dx * s * spread,
    y: s * 0.55 + dy * s * spread * 0.8,
    r: s * r * grow * (k === 0 ? 1 : shrink),
  }));
}

function circles(ctx, list, grow = 1, dx = 0, dy = 0) {
  ctx.beginPath();
  for (const c of list) {
    ctx.moveTo(c.x + dx + c.r * grow, c.y + dy);
    ctx.arc(c.x + dx, c.y + dy, c.r * grow, 0, Math.PI * 2);
  }
}

// Every lobe outlined first, then filled over: one cloud with an outline only round its edge.
function puff(ctx, s, i) {
  const list = lobesAt(s, i).filter((c) => c.r > 1);
  circles(ctx, list);
  ctx.lineWidth = s * 0.03;
  ctx.strokeStyle = DUST.ink;
  ctx.stroke();
  ctx.fillStyle = DUST.dark;
  ctx.fill();
  circles(ctx, list, 0.78, -s * 0.012, -s * 0.016);
  ctx.fillStyle = DUST.light;
  ctx.fill();
}

export const BLOBS = { pow, splat, drop, puff };
