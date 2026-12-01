// The textures of a diorama: the kit's paintings (art/kit/, listed in content/kit/index.json), and two small ones
// drawn here: the chimney's bricks and a soft disc for round shadows and glows.
//
//   loadPiece(url, type, anisotropy) -> Promise<THREE.Texture>   type: the piece's type in the index. A wall
//                                       repeats sideways, a roof repeats both ways. A painting that does not load
//                                       is an error that names it.
//   bricks() -> THREE.CanvasTexture
//   softDisc() -> THREE.CanvasTexture   white, fading to nothing at its rim; a material's colour tints it

import * as THREE from "../../../vendor/three/three.module.js";
import { patchImages } from "../loader.js";

const loader = new THREE.TextureLoader();
patchImages(); // a painting is tried twice more before it is an error

export function loadPiece(url, type, anisotropy) {
  const failed = () => {
    throw new Error(`the kit painting ${url} did not load`);
  };
  return loader.loadAsync(url).then((texture) => {
    texture.colorSpace = THREE.SRGBColorSpace;
    texture.anisotropy = anisotropy;
    if (type === "wall" || type === "roof") texture.wrapS = THREE.RepeatWrapping;
    if (type === "wall" || type === "roof") texture.wrapT = THREE.RepeatWrapping; // a wall's cap lies flat on it
    return texture;
  }, failed);
}

export function softDisc() {
  const canvas = document.createElement("canvas");
  canvas.width = 96;
  canvas.height = 96;
  const ctx = canvas.getContext("2d");
  const gradient = ctx.createRadialGradient(48, 48, 0, 48, 48, 48);
  gradient.addColorStop(0, "rgba(255,255,255,1)");
  gradient.addColorStop(0.55, "rgba(255,255,255,0.55)");
  gradient.addColorStop(1, "rgba(255,255,255,0)");
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, 96, 96);
  return new THREE.CanvasTexture(canvas);
}

// bricks(), canvasTexture() and seeded(): copied from the proof of concept, unchanged.

function canvasTexture(canvas, repeat) {
  const t = new THREE.CanvasTexture(canvas);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
}

// A seeded random, so every load draws the same.
export function seeded(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

export function bricks() {
  const c = document.createElement("canvas");
  c.width = 256;
  c.height = 256;
  const g = c.getContext("2d");
  const rand = seeded(11);
  g.fillStyle = "#3a2018";
  g.fillRect(0, 0, 256, 256);
  const bw = 64;
  const bh = 32;
  for (let row = 0; row < 8; row++) {
    for (let col = -1; col < 5; col++) {
      const x = col * bw + (row % 2) * (bw / 2);
      const y = row * bh;
      const tone = 150 + rand() * 50;
      g.fillStyle = `rgb(${tone + 20}, ${tone * 0.45}, ${tone * 0.3})`;
      g.fillRect(x + 3, y + 3, bw - 6, bh - 6);
      g.strokeStyle = "#1c0f0a";
      g.lineWidth = 3;
      g.strokeRect(x + 3, y + 3, bw - 6, bh - 6);
      g.fillStyle = "rgba(255, 220, 190, 0.25)";
      g.fillRect(x + 6, y + 6, bw - 20, 4);
    }
  }
  return canvasTexture(c, true);
}
