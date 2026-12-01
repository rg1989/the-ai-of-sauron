// The squares a cone or a cube covers, tinted on the ground (docs/heroes.md section 8): a soft fill with a brighter
// edge round the outside of the set, under the figures like the hover square (ORDER.marks: it tests depth and
// writes none). Two layers: the preview the page sets while the pointer is on a foe (setArea), and the flash of a
// cast that every screen shows (flashArea: it holds, then fades). The preview hides while a flash shows, so the
// two never fight on the caster's own screen.
//
//   makeAreas(stage) -> {setArea(cells | null, colour), flashArea(cells, colour, now), frame(t)}
//   areaBox(cells) -> {x, y, w, h}; areaEdges(cells) -> [[[x, y], [x, y]]] the outside sides, in square corners
//   flashOpacity(ms since the flash began) -> 0..1; FLASH_HOLD_MS, FLASH_FADE_MS
//   makeAreaLayer(stage, order, look = AREA_LOOK) -> {mesh, material, show(cells | null, colour)}   one tinted set
//     of squares (a figure's reach: watch-mark.js); look: the alphas {fill, edge, glow} of the white paint and, if
//     not the spell areas', the widths {edgeWidth, glowWidth} in canvas pixels (64 a square)

import * as THREE from "../../vendor/three/three.module.js";
import { ORDER } from "./order.js";

export const FLASH_HOLD_MS = 900;
export const FLASH_FADE_MS = 600;
const DETAIL = 64; // canvas pixels per square
export const AREA_LOOK = { fill: 0.34, edge: 0.95, glow: 0.35 };
const LIFT = 0.012; // squares above the ground, just over the hover square

export function areaBox(cells) {
  const xs = cells.map((c) => c[0]);
  const ys = cells.map((c) => c[1]);
  const x = Math.min(...xs);
  const y = Math.min(...ys);
  return { x, y, w: Math.max(...xs) - x + 1, h: Math.max(...ys) - y + 1 };
}

// Each side of each square that no other square of the set shares.
export function areaEdges(cells) {
  const has = new Set(cells.map(([x, y]) => `${x},${y}`));
  const edges = [];
  for (const [x, y] of cells) {
    if (!has.has(`${x},${y - 1}`))
      edges.push([
        [x, y],
        [x + 1, y],
      ]);
    if (!has.has(`${x},${y + 1}`))
      edges.push([
        [x, y + 1],
        [x + 1, y + 1],
      ]);
    if (!has.has(`${x - 1},${y}`))
      edges.push([
        [x, y],
        [x, y + 1],
      ]);
    if (!has.has(`${x + 1},${y}`))
      edges.push([
        [x + 1, y],
        [x + 1, y + 1],
      ]);
  }
  return edges;
}

export function flashOpacity(elapsed) {
  if (elapsed < 0) return 0;
  if (elapsed <= FLASH_HOLD_MS) return 1;
  return Math.max(0, 1 - (elapsed - FLASH_HOLD_MS) / FLASH_FADE_MS);
}

function strokeEdges(ctx, edges, box, width, colour) {
  ctx.beginPath();
  for (const [a, b] of edges) {
    ctx.moveTo((a[0] - box.x) * DETAIL, (a[1] - box.y) * DETAIL);
    ctx.lineTo((b[0] - box.x) * DETAIL, (b[1] - box.y) * DETAIL);
  }
  ctx.lineWidth = width;
  ctx.lineCap = "round";
  ctx.strokeStyle = colour;
  ctx.stroke();
}

const white = (alpha) => `rgba(255,255,255,${alpha})`;

// White on a clear canvas; the material's colour tints it.
function paint(canvas, cells, box, look) {
  canvas.width = box.w * DETAIL;
  canvas.height = box.h * DETAIL;
  const ctx = canvas.getContext("2d");
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = white(look.fill);
  for (const [x, y] of cells) ctx.fillRect((x - box.x) * DETAIL, (y - box.y) * DETAIL, DETAIL, DETAIL);
  const edges = areaEdges(cells);
  if (look.glow) strokeEdges(ctx, edges, box, look.glowWidth ?? 14, white(look.glow));
  if (look.edge) strokeEdges(ctx, edges, box, look.edgeWidth ?? 5, white(look.edge));
}

export function makeAreaLayer(stage, order, look = AREA_LOOK) {
  const canvas = document.createElement("canvas");
  const material = new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false });
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), material);
  mesh.renderOrder = order;
  mesh.visible = false;
  stage.scene.add(mesh);

  let painted = ""; // the cells and colour on the canvas now: the page asks again every hover check

  function show(cells, colour) {
    if (!cells || !cells.length) return void (mesh.visible = false);
    mesh.visible = true;
    const key = JSON.stringify([cells, colour]);
    if (key === painted) return;
    painted = key;
    const box = areaBox(cells);
    paint(canvas, cells, box, look);
    material.map?.dispose(); // a new canvas size needs a new upload
    material.map = new THREE.CanvasTexture(canvas);
    material.color.set(colour);
    material.needsUpdate = true;
    mesh.scale.set(box.w, 1, box.h);
    mesh.position.set(box.x + box.w / 2, LIFT, box.y + box.h / 2);
  }
  return { mesh, material, show };
}

export function makeAreas(stage) {
  const preview = makeAreaLayer(stage, ORDER.marks);
  const flash = makeAreaLayer(stage, ORDER.marks);
  let wanted = false; // the page asked for a preview
  let began = null; // when the flash began, or null

  function setArea(cells, colour = "#ffe08a") {
    wanted = Boolean(cells && cells.length);
    if (wanted) preview.show(cells, colour);
    preview.mesh.visible = wanted && began === null;
  }

  function flashArea(cells, colour, now) {
    flash.show(cells, colour);
    began = cells && cells.length ? now : null;
    preview.mesh.visible = wanted && began === null;
  }

  function frame(t) {
    if (began === null) return;
    const opacity = flashOpacity(t - began);
    flash.material.opacity = opacity;
    if (opacity > 0) return;
    began = null;
    flash.mesh.visible = false;
    preview.mesh.visible = wanted;
  }

  return { setArea, flashArea, frame };
}
