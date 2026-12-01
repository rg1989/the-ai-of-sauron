// A figure's vision painted on the ground (docs/sight-and-sneak.md section 5): the shapes of watch-cone.js on one
// canvas, white with alpha (the material's colour tints it), laid flat over the ground under the figures
// (ORDER.marks: it tests depth and writes none). From the bottom: the hearing ring, faint, all round (not under the
// cone, so the cone reads as one even shape); the cone, a soft fill with a brighter outline; the sneaking cone, the
// same again inside it, stronger.
//
//   makeVisionLayer(stage, order, look) -> {mesh, material, show(shapes | null, colour)}
//     shapes: watch-cone.js visionShapes; look: {ring, ringEdge, cone, coneEdge, sneak, sneakEdge} alphas
//   shapesBox(shapes) -> {x, y, w, h} | null   the squares the shapes cover, a little round them

import * as THREE from "../../vendor/three/three.module.js";

const DETAIL = 48; // canvas pixels per square
const MOST = 2048; // canvas pixels at most on a side
const PAD = 0.25; // squares round the shapes, for the outline
const LIFT = 0.013; // squares above the ground, over the reach's squares

const white = (alpha) => `rgba(255,255,255,${alpha})`;

export function shapesBox(shapes) {
  const points = [shapes.cone, shapes.sneak, shapes.ring].filter(Boolean).flat();
  if (!points.length) return null;
  const xs = points.map((p) => p[0]);
  const ys = points.map((p) => p[1]);
  const x = Math.min(...xs) - PAD;
  const y = Math.min(...ys) - PAD;
  return { x, y, w: Math.max(...xs) + PAD - x, h: Math.max(...ys) + PAD - y };
}

function trace(ctx, points, box, scale) {
  ctx.moveTo((points[0][0] - box.x) * scale, (points[0][1] - box.y) * scale);
  for (const [x, y] of points.slice(1)) ctx.lineTo((x - box.x) * scale, (y - box.y) * scale);
  ctx.closePath();
}

function shape(ctx, points, box, scale, fill, edge, width) {
  ctx.beginPath();
  trace(ctx, points, box, scale);
  ctx.fillStyle = white(fill);
  ctx.fill();
  ctx.lineWidth = width;
  ctx.lineJoin = "round";
  ctx.strokeStyle = white(edge);
  ctx.stroke();
}

// The ring everywhere but under the cone.
function ring(ctx, shapes, box, scale, look) {
  ctx.save();
  if (shapes.cone) {
    ctx.beginPath();
    ctx.rect(0, 0, ctx.canvas.width, ctx.canvas.height);
    trace(ctx, shapes.cone, box, scale);
    ctx.clip("evenodd");
  }
  shape(ctx, shapes.ring, box, scale, look.ring, look.ringEdge, 2);
  ctx.restore();
}

function paint(canvas, shapes, box, look) {
  const scale = Math.min(DETAIL, MOST / Math.max(box.w, box.h));
  canvas.width = Math.ceil(box.w * scale);
  canvas.height = Math.ceil(box.h * scale);
  const ctx = canvas.getContext("2d");
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  if (shapes.ring) ring(ctx, shapes, box, scale, look);
  if (shapes.cone) shape(ctx, shapes.cone, box, scale, look.cone, look.coneEdge, 3);
  if (shapes.sneak) shape(ctx, shapes.sneak, box, scale, look.sneak, look.sneakEdge, 2.5);
}

export function makeVisionLayer(stage, order, look) {
  const canvas = document.createElement("canvas");
  const material = new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false });
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), material);
  mesh.renderOrder = order;
  mesh.visible = false;
  stage.scene.add(mesh);

  function show(shapes, colour) {
    const box = shapes && shapesBox(shapes);
    if (!box) return void (mesh.visible = false);
    mesh.visible = true;
    paint(canvas, shapes, box, look);
    material.map?.dispose(); // a new canvas size needs a new upload
    material.map = new THREE.CanvasTexture(canvas);
    material.color.set(colour);
    material.needsUpdate = true;
    mesh.scale.set(box.w, 1, box.h);
    mesh.position.set(box.x + box.w / 2, LIFT, box.y + box.h / 2);
  }
  return { mesh, material, show };
}
