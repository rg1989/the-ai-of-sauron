// What lies on the ground of the board: the grid (drawn on a canvas that the ground's shader lays over the
// painting), the hover square, the walk path and the rings of cold fire on the ways out. Ported from the old
// board3d/marks.js; the move range, the door bars, the token squares, the fires and the embers are gone. The marks
// test depth and write none (ORDER.marks), so a wall in front hides them.
//
//   makeMarks(stage) -> {texture, draw(zone), setHover(cell, colour), setPath(cells), setExits(cells), frame(t)}
//     cell: [x, y] or null; cells: [[x, y]] or null

import * as THREE from "../../vendor/three/three.module.js";
import { ORDER } from "./order.js";

const DETAIL = 48; // canvas pixels per square
const PATH_GAP = 0.17; // squares between the dots of the walk path
const EXIT_PULSE = 2600; // ms, one breath of a way out's ring (diorama/indoors.js EXIT_BREATH)
const RING_AT = 0.72; // the ring's line, as a share of its half-width
const RING_SIZE = 1.15; // squares across
const FIRE_TALL = 0.55; // squares: the highest a tongue of a way out's fire reaches
const FIRE_ROUND = (RING_SIZE / 2) * RING_AT; // the fire stands on the ring's line
const GRID = "rgba(234,223,205,0.24)";

function canvasOf(w, h) {
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  return canvas;
}

// A soft white disc; a material's colour tints it.
function glowTexture() {
  const canvas = canvasOf(128, 128);
  const ctx = canvas.getContext("2d");
  const gradient = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
  gradient.addColorStop(0, "rgba(255,255,255,0.9)");
  gradient.addColorStop(0.4, "rgba(255,255,255,0.35)");
  gradient.addColorStop(1, "rgba(255,255,255,0)");
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, 128, 128);
  return new THREE.CanvasTexture(canvas);
}

// How much of a ring's light lies at r (0 at the middle, 1 at the edge): a thin line, a glow inside it.
function ringAlpha(r) {
  const line = Math.exp(-(((r - RING_AT) / 0.045) ** 2));
  const inner = r < RING_AT ? 0.35 * Math.exp(-(((r - RING_AT) / 0.2) ** 2)) + 0.12 : 0;
  const outer = r >= RING_AT ? 0.4 * Math.exp(-(((r - RING_AT) / 0.12) ** 2)) : 0;
  return Math.min(1, line + inner + outer);
}

function ringTexture() {
  const canvas = canvasOf(128, 128);
  const ctx = canvas.getContext("2d");
  const image = ctx.createImageData(128, 128);
  for (let y = 0; y < 128; y++) {
    for (let x = 0; x < 128; x++) {
      const i = (y * 128 + x) * 4;
      image.data.fill(255, i, i + 3);
      image.data[i + 3] = 255 * ringAlpha(Math.hypot(x - 63.5, y - 63.5) / 63.5);
    }
  }
  ctx.putImageData(image, 0, 0);
  return new THREE.CanvasTexture(canvas);
}

function hoverTexture() {
  const canvas = canvasOf(64, 64);
  const ctx = canvas.getContext("2d");
  ctx.beginPath();
  ctx.roundRect(2, 2, 60, 60, 6);
  ctx.fillStyle = "rgba(255,255,255,0.16)";
  ctx.fill();
  ctx.lineWidth = 3;
  ctx.strokeStyle = "#fff";
  ctx.stroke();
  return new THREE.CanvasTexture(canvas);
}

function dotTexture() {
  const canvas = canvasOf(32, 32);
  const ctx = canvas.getContext("2d");
  ctx.beginPath();
  ctx.arc(16, 16, 13, 0, Math.PI * 2);
  ctx.fillStyle = "#fff";
  ctx.fill();
  return new THREE.CanvasTexture(canvas);
}

// A wall of cold fire round a way out's ring: an open tube whose flames lick up and die away.
const FIRE_VERTEX = /* glsl */ `
varying vec3 vLocal;
void main() {
  vLocal = position;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}`;

const FIRE_FRAGMENT = /* glsl */ `
uniform float time;
uniform float breath;
uniform float tall;
varying vec3 vLocal;
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  float a = mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x);
  float b = mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x);
  return mix(a, b, f.y);
}
void main() {
  float up = clamp(vLocal.y / tall, 0.0, 1.0);
  float angle = atan(vLocal.z, vLocal.x);
  vec2 round = vec2(cos(angle), sin(angle)) * 2.6; // no seam round the tube
  float rise = up * 2.4 - time * 1.3;
  float n = noise(round + rise) * 0.65 + noise(round * 2.3 + rise * 1.8 + 7.0) * 0.35;
  float top = (0.3 + 0.7 * n) * (0.8 + 0.2 * breath);
  float body = clamp(1.0 - up / max(top, 0.05), 0.0, 1.0);
  float foot = 0.6 * exp(-up * 9.0);
  float alpha = clamp(pow(body, 0.8) * 1.6 + foot, 0.0, 1.0) * smoothstep(0.0, 0.04, up);
  vec3 colour = mix(vec3(0.05, 0.32, 0.95), vec3(0.75, 0.93, 1.0), pow(body, 1.6));
  gl_FragColor = vec4(colour, alpha * (0.8 + 0.2 * breath));
}`;

function fireMaterial() {
  return new THREE.ShaderMaterial({
    uniforms: { time: { value: 0 }, breath: { value: 1 }, tall: { value: FIRE_TALL } },
    vertexShader: FIRE_VERTEX,
    fragmentShader: FIRE_FRAGMENT,
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
  });
}

// A plane that lies on the ground, its middle at the mesh's position.
function lying(texture, colour, additive) {
  const material = new THREE.MeshBasicMaterial({
    map: texture,
    color: colour,
    transparent: true,
    depthWrite: false,
    blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending,
  });
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), material);
  mesh.renderOrder = ORDER.marks;
  return mesh;
}

function drawGrid(ctx, W, H) {
  ctx.beginPath();
  for (let x = 1; x < W; x++) {
    ctx.moveTo(x, 0);
    ctx.lineTo(x, H);
  }
  for (let y = 1; y < H; y++) {
    ctx.moveTo(0, y);
    ctx.lineTo(W, y);
  }
  ctx.lineWidth = 0.03;
  ctx.strokeStyle = GRID;
  ctx.stroke();
}

// The dots of a path through the middles of its squares, PATH_GAP apart.
export function pathDots(cells) {
  const dots = [];
  for (let i = 1; i < cells.length; i++) {
    const [ax, ay] = cells[i - 1];
    const [bx, by] = cells[i];
    const steps = Math.max(1, Math.round(Math.hypot(bx - ax, by - ay) / PATH_GAP));
    for (let s = 0; s < steps; s++) {
      dots.push(ax + 0.5 + ((bx - ax) * s) / steps, 0.02, ay + 0.5 + ((by - ay) * s) / steps);
    }
  }
  const [endX, endY] = cells[cells.length - 1];
  dots.push(endX + 0.5, 0.02, endY + 0.5);
  return dots;
}

function makePath() {
  const material = new THREE.PointsMaterial({
    map: dotTexture(),
    color: 0x7fdc6a,
    size: 0.3,
    transparent: true,
    depthWrite: false,
  });
  const path = new THREE.Points(new THREE.BufferGeometry(), material);
  path.renderOrder = ORDER.marks;
  path.visible = false;
  path.frustumCulled = false;
  return path;
}

// A way out: a ring of cold fire on its square, flames round it, and a soft glow on the ground.
function exitParts([x, y], i, look) {
  const pool = lying(look.glow, 0x2f8fff, true);
  pool.scale.set(1.8, 1, 1.8);
  pool.userData = { i, peak: 0.35 };
  const circle = lying(look.ring, 0x8fd0ff, true);
  circle.scale.set(RING_SIZE, 1, RING_SIZE);
  circle.userData = { i, peak: 1 };
  const tube = new THREE.CylinderGeometry(FIRE_ROUND, FIRE_ROUND, FIRE_TALL, 48, 1, true);
  const wall = new THREE.Mesh(tube.translate(0, FIRE_TALL / 2, 0), look.fire);
  wall.renderOrder = ORDER.marks;
  for (const part of [pool, circle, wall]) part.position.set(x + 0.5, 0.01, y + 0.5);
  return [pool, circle, wall];
}

export function makeMarks(stage) {
  const canvas = canvasOf(1, 1);
  const ctx = canvas.getContext("2d");
  const texture = new THREE.CanvasTexture(canvas);
  texture.flipY = false; // the canvas's top row is the north edge of the zone, as in the ground's shader
  const look = { glow: glowTexture(), ring: ringTexture(), fire: fireMaterial() };
  const hover = lying(hoverTexture(), 0xffffff, false);
  hover.visible = false;
  const path = makePath();
  const exits = new THREE.Group();
  stage.scene.add(hover, path, exits);

  function draw(zone) {
    const limit = stage.renderer.capabilities.maxTextureSize;
    const detail = Math.max(1, Math.min(DETAIL, Math.floor(limit / Math.max(zone.width, zone.height))));
    canvas.width = zone.width * detail;
    canvas.height = zone.height * detail;
    texture.dispose(); // the GPU keeps a texture's size: a new size needs a new upload
    ctx.setTransform(detail, 0, 0, detail, 0, 0);
    ctx.clearRect(0, 0, zone.width, zone.height);
    drawGrid(ctx, zone.width, zone.height);
    texture.needsUpdate = true;
  }

  function setHover(cell, colour = "#fff1c2") {
    hover.visible = !!cell;
    if (!cell) return;
    hover.position.set(cell[0] + 0.5, 0.01, cell[1] + 0.5);
    hover.material.color.set(colour);
  }

  function setPath(cells) {
    path.visible = !!cells && cells.length > 1;
    if (!path.visible) return;
    path.geometry.dispose();
    path.geometry = new THREE.BufferGeometry();
    path.geometry.setAttribute("position", new THREE.Float32BufferAttribute(pathDots(cells), 3));
  }

  function setExits(cells) {
    for (const old of [...exits.children]) {
      exits.remove(old);
      old.geometry.dispose();
      if (old.material !== look.fire) old.material.dispose();
    }
    cells.forEach((cell, i) => exits.add(...exitParts(cell, i, look)));
  }

  function frame(t) {
    const breath = Math.sin((t / EXIT_PULSE) * Math.PI * 2);
    look.fire.uniforms.time.value = t / 1000;
    look.fire.uniforms.breath.value = 0.5 + 0.5 * breath;
    for (const part of exits.children) {
      const { i, peak } = part.userData;
      if (peak) part.material.opacity = peak * (0.7 + 0.3 * Math.sin((t / EXIT_PULSE) * Math.PI * 2 - i));
    }
  }

  return { texture, draw, setHover, setPath, setExits, frame };
}
