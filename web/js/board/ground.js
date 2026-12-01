// The ground of the board: the zone's painted bare ground on one plane from (0, 0) to (W, H), drawn by one shader.
// The shader also lays the marks canvas (the grid, marks.js) on the painting, makes water shimmer, cuts the holes
// of a drop (a chasm) and lights the squares under a roof with the room's light (diorama/indoors.js). Ported from
// the old board3d/ground.js with the fog of war (diorama/fog.js) and without the haze, the table and the tile
// fallback: a painting that does not load is an error that names it. The ground writes no depth (ORDER.ground).
//
//   makeGround(stage) -> ground
//   load(zone, url) -> Promise       the plane and the per-square textures take the zone's size; the painting loads
//   setMarks(texture), setWater(bytes), setIndoor(bytes)   bytes: 4 a square, row by row from the north
//   setDrop(bytes, scale)            where the ground falls away, `scale` texels a square, or null for none
//   setRoom(tint, lamps, fill, figure)   the light under a roof (diorama/indoors.js lampsFor)
//   setLook({tint, linear, haze})    the preset's tint; linear colours for the post pass; haze (sRGB) past the edge
//   lid(shape) -> mesh               a mesh that wears the painting as the ground does, by its uv, and writes depth
//   setFog(fog)                      {seen, known} hex strings (docs/contracts.md section 2), or null: no fog
//   fogAt(x, z) -> {seen, known}     how seen and known a point is now (diorama/fog.js)
//   setEye(yaw)                      the camera's yaw: past the edge on its side the haze comes sooner (diorama/fog.js)
//   frame(t), dispose()
//   room                             the uniforms of the room light and the fog, for lit materials
//                                    (diorama/room-light.js)

import * as THREE from "../../vendor/three/three.module.js";
import { FOG_GLSL, makeFog } from "./diorama/fog.js";
import { buildingSquares, goalsOf } from "./diorama/fog-bits.js";
import { INDOOR_GLSL, LAMPS } from "./diorama/indoors.js";
import { beyondOf, pixelsOf, plainBeyond } from "./ground-beyond.js";
import { ORDER } from "./order.js";
import { retried } from "./retry.js";

const VERTEX = `
varying vec2 vUv;
void main() {
  vUv = uv;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}`;

// Colours stay as the painting has them (sRGB in, sRGB out), so the ground looks as painted.
const FRAGMENT = `
${INDOOR_GLSL}
uniform sampler2D painting;
uniform sampler2D marks;
uniform sampler2D water;
uniform sampler2D drop;
uniform float time;
uniform vec2 grid;
${FOG_GLSL}
uniform vec3 tint;
uniform float linear;
uniform vec4 beyond; // plain ground past the edge (ground-beyond.js): rgb, and 1 when the zone asks for it
varying vec2 vUv;

void main() {
  vec3 colour = texture2D(painting, vUv).rgb; // mirrored past the map's edge
  vec2 square = vUv * grid;
  float past = max(max(-square.x, square.x - grid.x), max(-square.y, square.y - grid.y)); // squares past the edge
  colour = mix(colour, beyond.rgb, beyond.a * smoothstep(0.0, 0.5, past));
  float onMap = step(0.0, vUv.x) * step(vUv.x, 1.0) * step(0.0, vUv.y) * step(vUv.y, 1.0);
  float wet = texture2D(water, vUv).r * onMap;
  // Waves that run slantwise, each its own way, so the water does not look chequered.
  float ripple = 0.5 * sin(dot(square, vec2(1.7, 1.1)) + time * 1.2);
  ripple += 0.35 * sin(dot(square, vec2(-1.3, 2.3)) - time * 0.8);
  ripple += 0.25 * sin(dot(square, vec2(3.1, -2.6)) + time * 1.9);
  colour = max(colour + wet * 0.08 * ripple, 0.0);

  // the grid lightens the painting by a share of its own value (a pale line on a dark cave floor would read as
  // tiles in a bathroom): as faint on dark ground as on light; no grid past the edge
  vec4 mark = texture2D(marks, vUv);
  float gridKeep = onMap * (1.0 - smoothstep(-0.5, 0.0, past)); // the grid fades out at the edge: no seam there
  colour = mix(colour, colour * (mark.rgb * 1.7) + 0.03, mark.a * gridKeep * (1.0 - 0.85 * wet)); // faint on water

  float hole = texture2D(drop, clamp(vUv, 0.0, 1.0)).r; // a chasm at the map's edge goes on past it
  float soft = max(fwidth(hole), 0.0001);
  float keep = 1.0 - smoothstep(0.5 - soft, 0.5 + soft, hole);
  if (keep <= 0.0) discard;
  vec3 painted = colour;
  colour *= tint;
  vec4 room = texture2D(indoor, vUv);
  float inside = smoothstep(0.5, 0.6, room.r) * onMap;
  if (inside > 0.0) {
    vec3 lamps = lampLight(vec3(square.x, 0.0, square.y), vec3(0.0, 1.0, 0.0), floor(room.g * 255.0 + 0.5));
    colour *= mix(vec3(1.0), indoorTint + lamps, inside);
  }
  // Out of doors a lamp adds its own light to the painting, whatever the light round it: a pool of its colour in
  // the dark of a cave, a soft warmth by day.
  vec3 near = lampSoft(lampLight(vec3(square.x, 0.0, square.y), vec3(0.0, 1.0, 0.0), 0.0)) * (1.0 - inside);
  // its colour held deep, so a blue glow on a brown floor is a blue pool and not a pale grey one
  near = max(mix(vec3(dot(near, vec3(0.3, 0.59, 0.11))), near, 1.25), 0.0);
  colour += (painted * 2.4 + 0.03) * near; // the painting lit in the lamp's colour, its grain kept: no flat disc
  // a soft shoulder on the brightest channel, the hue kept: a pool by a crystal never burns to white or to a
  // flat hot colour
  float top = max(max(colour.r, colour.g), max(colour.b, 0.0001));
  float held = top < 0.7 ? top : 0.7 + (top - 0.7) / (1.0 + (top - 0.7) * 2.2);
  colour *= held / top;
  colour = fogged(pow(max(colour, 0.0), vec3(2.2)), square); // the fog works in linear light, as on lit things
  if (linear < 0.5) colour = pow(colour, vec3(1.0 / 2.2));
  gl_FragColor = vec4(colour, keep);
}`;

// A plane on the ground from (-SKIRT, -SKIRT) to (W + SKIRT, H + SKIRT): past the map's edge the painting runs on
// mirrored (the trees and the road go on into the distance; a zone's "beyond": "plain" asks for plain ground there:
// ground-beyond.js) and melts into the far haze (fog.js), the backdrop's colour: no line where the map ends. Its uv
// is 0 to 1 over the map itself; the top-left corner of the texture is the north-west corner of the zone.
const SKIRT = 40; // far enough that the haze covers its end (fog.js)

function plane(W, H) {
  const geometry = new THREE.BufferGeometry();
  const [x0, z0, x1, z1] = [-SKIRT, -SKIRT, W + SKIRT, H + SKIRT];
  geometry.setAttribute(
    "position",
    new THREE.Float32BufferAttribute([x0, 0, z0, x1, 0, z0, x0, 0, z1, x1, 0, z1], 3),
  );
  const [u0, v0, u1, v1] = [x0 / W, z0 / H, x1 / W, z1 / H];
  geometry.setAttribute("uv", new THREE.Float32BufferAttribute([u0, v0, u1, v0, u0, v1, u1, v1], 2));
  geometry.setIndex([0, 2, 1, 2, 3, 1]);
  return geometry;
}

function squareTexture(W, H, fill) {
  const texture = new THREE.DataTexture(new Uint8Array(W * H * 4).fill(fill), W, H);
  texture.magFilter = THREE.LinearFilter;
  texture.minFilter = THREE.LinearFilter;
  texture.needsUpdate = true;
  return texture;
}

function imageOnce(url, signal) {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => resolve(image);
    image.onerror = () => reject(new Error(`the ground painting ${url} did not load`));
    signal?.addEventListener("abort", () => (image.src = "")); // a try that ran out of time stops its request
    image.src = url;
  });
}

// tried again (and given up after a time limit, retry.js) before it is an error that names the painting
const loadImage = (url) => retried((signal) => imageOnce(url, signal), `the ground painting ${url}`);

// The image itself, or a smaller copy when it is larger than the GPU takes.
function fitted(image, limit) {
  const w = image.naturalWidth || image.width;
  const h = image.naturalHeight || image.height;
  const scale = Math.min(1, limit / Math.max(w, h));
  if (scale === 1) return image;
  const canvas = document.createElement("canvas");
  canvas.width = Math.floor(w * scale);
  canvas.height = Math.floor(h * scale);
  canvas.getContext("2d").drawImage(image, 0, 0, canvas.width, canvas.height);
  return canvas;
}

function makeUniforms() {
  return {
    painting: { value: null },
    marks: { value: squareTexture(1, 1, 0) },
    water: { value: squareTexture(1, 1, 0) },
    drop: { value: squareTexture(1, 1, 0) },
    time: { value: 0 },
    grid: { value: new THREE.Vector2(1, 1) },
    tint: { value: new THREE.Vector3(1, 1, 1) },
    linear: { value: 0 },
    beyond: { value: new THREE.Vector4(0, 0, 0, 0) },
    indoor: { value: squareTexture(1, 1, 0) },
    indoorTint: { value: new THREE.Vector3(1, 1, 1) },
    indoorFill: { value: new THREE.Vector3(0, 0, 0) },
    figureFill: { value: new THREE.Vector3(0, 0, 0) },
    lampAt: { value: Array.from({ length: LAMPS }, () => new THREE.Vector4()) },
    lampTone: { value: Array.from({ length: LAMPS }, () => new THREE.Vector4()) },
  };
}

// Copies bytes into a per-square texture, or clears it when they do not fit.
function fill(texture, bytes) {
  const data = texture.image.data;
  if (bytes && bytes.length === data.length) data.set(bytes);
  else data.fill(0);
  texture.needsUpdate = true;
}

// A new zone: the plane and the per-square textures take its size.
function shape(mesh, uniforms, W, H) {
  mesh.geometry.dispose();
  mesh.geometry = plane(W, H);
  for (const name of ["water", "drop", "indoor"]) {
    uniforms[name].value.dispose();
    uniforms[name].value = squareTexture(W, H, 0);
  }
  uniforms.grid.value.set(W, H);
}

function paintingOf(image, renderer) {
  const painting = new THREE.Texture(fitted(image, renderer.capabilities.maxTextureSize));
  painting.flipY = false;
  painting.wrapS = THREE.MirroredRepeatWrapping; // past the map's edge the painting runs on, mirrored
  painting.wrapT = THREE.MirroredRepeatWrapping;
  painting.anisotropy = renderer.capabilities.getMaxAnisotropy();
  painting.needsUpdate = true;
  return painting;
}

function setDrop(uniforms, bytes, scale = 1) {
  const { x: W, y: H } = uniforms.grid.value;
  const now = uniforms.drop.value;
  if (now.image.width !== W * scale || now.image.height !== H * scale) {
    now.dispose();
    uniforms.drop.value = squareTexture(W * scale, H * scale, 0);
  }
  fill(uniforms.drop.value, bytes);
}

// A lamp past the list is off (radius 0).
function setRoom(uniforms, tint = [1, 1, 1], lamps = [], fillLight = [0, 0, 0], figure = [0, 0, 0]) {
  uniforms.figureFill.value.set(...figure);
  uniforms.indoorTint.value.set(...tint);
  uniforms.indoorFill.value.set(...fillLight);
  uniforms.lampAt.value.forEach((at, i) => {
    const lamp = lamps[i];
    at.set(lamp?.x || 0, lamp?.y || 0, lamp?.z || 0, lamp ? lamp.radius : 0);
    uniforms.lampTone.value[i].set(...(lamp ? lamp.colour : [0, 0, 0]), lamp ? lamp.number : 0);
  });
}

const gridOf = (uniforms) => [uniforms.grid.value.x, uniforms.grid.value.y];

function setLook(uniforms, { tint = [1, 1, 1], linear = false, haze = [0, 0, 0] } = {}) {
  uniforms.tint.value.set(...tint);
  uniforms.linear.value = linear ? 1 : 0;
  uniforms.edgeHaze.value.set(...haze.map((k) => Math.pow(k, 2.2))); // the fog works in linear light
}

// The uniforms lit materials share with the ground: the room light and the fog.
const ROOM = "grid indoor indoorTint indoorFill figureFill lampAt lampTone fogMap fogOn edgeHaze edgeEye";
const roomOf = (uniforms) => Object.fromEntries(ROOM.split(" ").map((name) => [name, uniforms[name]]));

// A mesh that wears the painting as the ground does and writes depth (the top of the rock).
function lidOf(geometry, raised) {
  const top = new THREE.Mesh(geometry, raised);
  top.renderOrder = ORDER.scenery;
  return top;
}

function marksSetter(uniforms) {
  let owned = uniforms.marks.value;
  return (texture) => {
    if (owned && texture !== owned) {
      owned.dispose();
      owned = null;
    }
    uniforms.marks.value = texture;
  };
}

function disposeGround(stage, mesh, material, raised, uniforms) {
  stage.scene.remove(mesh);
  mesh.geometry.dispose();
  material.dispose();
  raised.dispose();
  for (const value of Object.values(uniforms)) if (value.value?.isTexture) value.value.dispose();
}

export function makeGround(stage) {
  const uniforms = makeUniforms();
  const shader = { uniforms, vertexShader: VERTEX, fragmentShader: FRAGMENT, alphaToCoverage: true };
  const material = new THREE.ShaderMaterial({ ...shader, depthTest: false, depthWrite: false });
  const raised = new THREE.ShaderMaterial(shader); // what lies above the ground: it tests and writes depth
  const mesh = new THREE.Mesh(plane(1, 1), material);
  mesh.renderOrder = ORDER.ground;
  mesh.visible = false;
  stage.scene.add(mesh);
  let wanted = null; // the url of the painting that loads now
  let buildings = [];

  async function load(zone, url) {
    wanted = url;
    mesh.visible = false;
    fog.set(null); // the play screen sends the new zone's fog with its next snapshot
    buildings = buildingSquares(zone); // a building in sight is seen whole (fog-bits.js)
    shape(mesh, uniforms, zone.width, zone.height);
    const image = await loadImage(url);
    if (wanted !== url) return;
    uniforms.painting.value?.dispose();
    uniforms.painting.value = paintingOf(image, stage.renderer);
    uniforms.beyond.value.set(...plainBeyond(zone, beyondOf(zone) ? pixelsOf(image) : null));
    mesh.visible = true;
  }

  const fog = makeFog(uniforms);
  const setMarks = marksSetter(uniforms);
  let last = 0;
  const still = !!globalThis.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  const frame = (t) => {
    uniforms.time.value = t / 1000;
    fog.frame(Math.min(100, t - last), still);
    last = t;
  };

  return {
    load,
    setMarks,
    setWater: (bytes) => fill(uniforms.water.value, bytes),
    setIndoor: (bytes) => fill(uniforms.indoor.value, bytes),
    setDrop: (bytes, scale) => setDrop(uniforms, bytes, scale),
    setRoom: (...light) => setRoom(uniforms, ...light),
    setLook: (look) => setLook(uniforms, look),
    lid: (geometry) => lidOf(geometry, raised),
    frame,
    setFog: (field) =>
      fog.set(goalsOf(field, uniforms.grid.value.x, uniforms.grid.value.y, buildings), ...gridOf(uniforms)),
    fogAt: (x, z) => fog.levelAt(x, z),
    setEye: (yaw) => uniforms.edgeEye.value.set(Math.sin(yaw), Math.cos(yaw)),
    dispose: () => disposeGround(stage, mesh, material, raised, uniforms),
    mesh,
    room: roomOf(uniforms),
  };
}
