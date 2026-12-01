// The small textures the board's effects are made of, drawn once on canvases and shared. Ported from the old
// board3d/vfx/textures.js (glow, spark, ring, impact, smoke) with a paper page for the burst of a caught
// creature. The light ones are white on black: an effect tints them and adds them over the scene (additive
// blending), so black is clear. The page is a real picture (normal blending, both sides).
//
//   tex(name) -> THREE.CanvasTexture     name: glow | spark | ring | impact | smoke | page

import * as THREE from "../../../vendor/three/three.module.js";

const made = new Map();

function soft(ctx, size, stops) {
  const half = size / 2;
  const fade = ctx.createRadialGradient(half, half, 0, half, half, half);
  stops.forEach(([at, alpha]) => fade.addColorStop(at, `rgba(255,255,255,${alpha})`));
  ctx.fillStyle = fade;
  ctx.fillRect(0, 0, size, size);
}

function lineOut(ctx, s, long, half) {
  const line = ctx.createLinearGradient(0, 0, long, 0);
  line.addColorStop(0, "rgba(255,255,255,1)");
  line.addColorStop(1, "rgba(255,255,255,0)");
  ctx.fillStyle = line;
  ctx.beginPath();
  ctx.moveTo(0, -s * half);
  ctx.lineTo(long, 0);
  ctx.lineTo(0, s * half);
  ctx.fill();
}

const DRAW = {
  glow: (ctx, s) =>
    soft(ctx, s, [
      [0, 1],
      [0.25, 0.75],
      [0.6, 0.18],
      [1, 0],
    ]),
  spark: (ctx, s) => {
    soft(ctx, s, [
      [0, 1],
      [0.12, 0.6],
      [0.35, 0],
    ]);
    ctx.translate(s / 2, s / 2);
    for (let i = 0; i < 4; i++) {
      ctx.rotate(Math.PI / 2);
      lineOut(ctx, s, s / 2, 0.03);
    }
  },
  ring: (ctx, s) => {
    const half = s / 2;
    const fade = ctx.createRadialGradient(half, half, half * 0.62, half, half, half);
    fade.addColorStop(0, "rgba(255,255,255,0)");
    fade.addColorStop(0.55, "rgba(255,255,255,1)");
    fade.addColorStop(0.7, "rgba(255,255,255,0.6)");
    fade.addColorStop(1, "rgba(255,255,255,0)");
    ctx.fillStyle = fade;
    ctx.fillRect(0, 0, s, s);
  },
  impact: (ctx, s) => {
    soft(ctx, s, [
      [0, 1],
      [0.1, 0.9],
      [0.22, 0],
    ]);
    ctx.translate(s / 2, s / 2);
    for (let i = 0; i < 16; i++) {
      ctx.save();
      ctx.rotate((i / 16) * Math.PI * 2 + (i % 2) * 0.12);
      lineOut(ctx, s, s * (i % 2 ? 0.36 : 0.48), 0.025);
      ctx.restore();
    }
  },
  smoke: (ctx, s) => {
    for (let i = 0; i < 9; i++) {
      const a = (i / 9) * Math.PI * 2;
      const r = s * (0.12 + 0.1 * ((i * 7) % 3));
      const x = s / 2 + Math.cos(a) * s * 0.16;
      const y = s / 2 + Math.sin(a) * s * 0.16;
      const fade = ctx.createRadialGradient(x, y, 0, x, y, r);
      fade.addColorStop(0, "rgba(255,255,255,0.5)");
      fade.addColorStop(1, "rgba(255,255,255,0)");
      ctx.fillStyle = fade;
      ctx.fillRect(0, 0, s, s);
    }
  },
  // A page of the Grand Bestiary: old paper, a ruled block of ink lines and a little sketch.
  page: (ctx, s) => {
    ctx.fillStyle = "#f3e6c4";
    ctx.fillRect(0, 0, s, s);
    ctx.strokeStyle = "#c9b48a";
    ctx.lineWidth = s * 0.03;
    ctx.strokeRect(s * 0.04, s * 0.04, s * 0.92, s * 0.92);
    ctx.fillStyle = "#5a4630";
    for (let row = 0; row < 6; row++) {
      const wide = row === 0 ? 0.5 : 0.72 - (row % 3) * 0.08;
      ctx.fillRect(s * 0.14, s * (0.16 + row * 0.1), s * wide, s * 0.035);
    }
    ctx.strokeStyle = "#7a5a3a";
    ctx.lineWidth = s * 0.025;
    ctx.beginPath();
    ctx.arc(s * 0.62, s * 0.8, s * 0.1, 0, Math.PI * 2);
    ctx.stroke();
  },
};

export function tex(name) {
  if (!made.has(name)) {
    const size = 128;
    const canvas = document.createElement("canvas");
    canvas.width = size;
    canvas.height = size;
    DRAW[name](canvas.getContext("2d"), size);
    const texture = new THREE.CanvasTexture(canvas);
    texture.colorSpace = THREE.SRGBColorSpace;
    made.set(name, texture);
  }
  return made.get(name);
}
