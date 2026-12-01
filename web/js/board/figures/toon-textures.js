// The strips of the 2D cartoon (toon-plan.js STRIPS), each drawn once on a canvas and shared by every part that
// plays it (toon-parts.js): a row of square frames, drawn by toon-strokes.js and toon-blobs.js. A real picture
// with its own colours and see-through background (normal blending), unlike the white glows of vfx-textures.js.
//
//   toonTex(name, paint) -> {texture, frames}    paint: a splat's or a drop's colours ("blood" | "pie")
//   frameUv(uv, i, frames)                       point a quad's uv attribute (PlaneGeometry) at frame i

import * as THREE from "../../../vendor/three/three.module.js";
import { STRIPS } from "./toon-plan.js";
import { BLOBS } from "./toon-blobs.js";
import { STROKES } from "./toon-strokes.js";

const made = new Map();
const DRAW = { ...STROKES, ...BLOBS };

function drawStrip(name, paint) {
  const { frames, size } = STRIPS[name];
  const canvas = document.createElement("canvas");
  canvas.width = frames * size;
  canvas.height = size;
  const ctx = canvas.getContext("2d");
  const keep = Math.ceil(size * 0.02); // a clear edge round each frame, for the small mipmaps
  for (let i = 0; i < frames; i++) {
    ctx.save();
    ctx.translate(i * size, 0);
    ctx.beginPath();
    ctx.rect(keep, keep, size - 2 * keep, size - 2 * keep);
    ctx.clip();
    DRAW[name](ctx, size, i, frames, paint);
    ctx.restore();
  }
  return canvas;
}

export function toonTex(name, paint = "blood") {
  if (!DRAW[name]) throw new Error(`no cartoon strip "${name}"`);
  const key = `${name}|${paint}`;
  if (!made.has(key)) {
    const texture = new THREE.CanvasTexture(drawStrip(name, paint));
    texture.colorSpace = THREE.SRGBColorSpace;
    // Shrunk to play distance a strip of thin lines (the speed lines, a twang) broke into a checker with no
    // mipmap; premultiplied, its mipmaps keep the edges clean (toon-parts.js blends it with ONE). A frame's
    // drawing keeps clear of its edges, so the small levels hardly bleed one frame into the next.
    texture.premultiplyAlpha = true;
    texture.generateMipmaps = true;
    texture.minFilter = THREE.LinearMipmapLinearFilter;
    made.set(key, { texture, frames: STRIPS[name].frames });
  }
  return made.get(key);
}

export function frameUv(uv, i, frames) {
  const u0 = i / frames;
  const u1 = (i + 1) / frames;
  uv.setXY(0, u0, 1);
  uv.setXY(1, u1, 1);
  uv.setXY(2, u0, 0);
  uv.setXY(3, u1, 0);
  uv.needsUpdate = true;
}
