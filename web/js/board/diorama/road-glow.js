// The light of a road off the map (diorama/index.js): a way to another place, as many games show one. A door of
// warm light stands across the road a few squares past the map's edge; its light lies on the road and widens toward
// the hero coming up it, soft rays slant down from it, and motes drift up in them. Faint at rest, it wells up under
// the pointer. The shaders are in road-glow-shaders.js.
//
//   roadsOf(exits, shafts, zone) -> [{cells, out: [dx, dy], from, to}]   the passages: ways out side by side on one
//                                   edge, with no shaft; out: the way off the map; from..to: the squares along it
//   makeRoadGlow(stage) -> {build(passages, zone), frame(t, levelOf, known, view), clear()}
//     levelOf(cell) -> the way out's light now (1 at rest, glows.js exitLevel); known(cell) -> it has been seen;
//     view: the camera's {yaw, tilt}: the door turns and lies back as the trees' cards do (cutouts.js), so it never
//     cuts through one in a straight line; from past the passage's edge (the door behind the camera) its light goes

import * as THREE from "../../../vendor/three/three.module.js";
import { ORDER } from "../order.js";
import { awayFrom } from "./beyond-plants.js";
import { LEAN } from "./cutouts.js";
import * as GLSL from "./road-glow-shaders.js";

const MOST = 4; // passages in one zone, at most
const OUT = 3; // squares past the edge the door stands
const TALL = 2.2; // squares: the door's height
const IN = 1.4; // squares into the map its light reaches on the road
const SPREAD = 2; // squares its light on the road widens by, from the door to its end
const RAYS = 6;
const MOTES = 30;
const HOT = 3.5; // a way out's level under the pointer (glows.js)
const REST = 0.05; // the light at rest, in linear light
const BRIGHT = 0.34; // and under the pointer
const WARM = new THREE.Color(1.0, 0.82, 0.52);

const outOf = (v, n) => (v <= 0 ? -1 : v >= n - 1 ? 1 : 0);

export function roadsOf(exits, shafts, zone) {
  const shafted = new Set(shafts.map(({ cell }) => cell.join()));
  const roads = exits
    .filter((cell) => !shafted.has(cell.join()))
    .map(([x, y]) => ({ cell: [x, y], out: [outOf(x, zone.width), outOf(y, zone.height)] }))
    .filter(({ out }) => out[0] !== 0 || out[1] !== 0);
  const passages = [];
  for (const { cell, out } of roads) {
    const along = out[0] === 0 ? cell[0] : cell[1];
    const same = passages.find(
      (p) => p.out.join() === out.join() && along >= p.from - 1 && along <= p.to + 1,
    );
    if (same) {
      same.cells.push(cell);
      same.from = Math.min(same.from, along);
      same.to = Math.max(same.to, along);
    } else passages.push({ cells: [cell], out, from: along, to: along });
  }
  return passages;
}

function material(vertexShader, fragmentShader, uniforms) {
  return new THREE.ShaderMaterial({
    uniforms,
    vertexShader,
    fragmentShader,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
  });
}

// A number from 0 up to 1 for a ray and a slot, the same on every load.
const hashOf = (i, k) => {
  const s = Math.sin(i * 12.9898 + k * 78.233) * 43758.5453;
  return s - Math.floor(s);
};

function makeRay(shared, i) {
  const uniforms = {
    ...shared,
    top: { value: new THREE.Vector3() },
    foot: { value: new THREE.Vector3() },
    wide: { value: new THREE.Vector2() },
    seed: { value: hashOf(i, 9) },
  };
  const geometry = new THREE.PlaneGeometry(2, 1, 1, 16).translate(0, 0.5, 0); // x: -1..1 across, y: 0..1 along
  const ray = new THREE.Mesh(geometry, material(GLSL.RAY_VERTEX, GLSL.RAY_FRAGMENT, uniforms));
  ray.frustumCulled = false; // the shader places it
  return ray;
}

function makeMotes(shared) {
  const seeds = Float32Array.from({ length: MOTES * 3 }, () => Math.random());
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(new Float32Array(MOTES * 3), 3));
  geometry.setAttribute("seed", new THREE.Float32BufferAttribute(seeds, 3));
  const motes = new THREE.Points(geometry, material(GLSL.MOTE_VERTEX, GLSL.MOTE_FRAGMENT, shared));
  motes.frustumCulled = false; // the shader places the motes
  return motes;
}

function makePassage() {
  const shared = {
    colour: { value: WARM },
    strength: { value: REST },
    time: { value: 0 },
    span: { value: 1 },
    box: { value: new THREE.Vector3(OUT, 1.8, IN * 0.4) },
    pixels: { value: 500 },
  };
  const door = new THREE.Mesh(
    new THREE.PlaneGeometry(1, TALL).translate(0, TALL / 2, 0),
    material(GLSL.DOOR_VERTEX, GLSL.DOOR_FRAGMENT, shared),
  );
  const ground = new THREE.Mesh(
    new THREE.BufferGeometry(),
    material(GLSL.DOOR_VERTEX, GLSL.GROUND_FRAGMENT, shared),
  );
  const rays = Array.from({ length: RAYS }, (_, i) => makeRay(shared, i));
  const motes = makeMotes(shared);
  const group = new THREE.Group();
  group.add(ground, ...rays, motes); // the door stands in the scene itself: it turns with the camera
  for (const part of [door, ...group.children]) part.renderOrder = ORDER.vfx;
  group.visible = false;
  door.visible = false;
  return { group, door, ground, rays, shared, passage: null };
}

// The light on the road: from the door (uv y 0) to a little way into the map (uv y 1), widening toward the map.
function groundShape(wide) {
  const shape = new THREE.PlaneGeometry(1, 1, 6, 12);
  const at = shape.attributes.position;
  const uv = shape.attributes.uv;
  for (let i = 0; i < at.count; i++) {
    const [u, v] = [uv.getX(i), uv.getY(i)];
    at.setXYZ(i, (u - 0.5) * (wide + SPREAD * v), 0.02, -OUT + (OUT + IN) * v);
  }
  return shape;
}

// The rays: from points on the door, down and out toward the road in front of it, in the board's own space.
function aimRays(one, road) {
  one.group.updateMatrixWorld(true);
  one.rays.forEach((ray, i) => {
    const x = (hashOf(i, 1) - 0.5) * road * 0.9;
    const top = new THREE.Vector3(x, 0.5 + 1.3 * hashOf(i, 2), -OUT);
    const foot = new THREE.Vector3(x * 1.8 + (hashOf(i, 3) - 0.5) * 0.8, 0, IN * (0.1 + 0.6 * hashOf(i, 4)));
    const u = ray.material.uniforms;
    u.top.value.copy(one.group.localToWorld(top));
    u.foot.value.copy(one.group.localToWorld(foot));
    u.wide.value.set(0.12 + 0.12 * hashOf(i, 5), 0.45 + 0.35 * hashOf(i, 6));
  });
}

// The passage's group stands on the edge line in the middle of the road; its +z points into the map.
function stand(one, passage, zone) {
  const { out, from, to } = passage;
  const road = to - from + 1;
  const wide = road + 1.2;
  const middle = (from + to + 1) / 2;
  one.door.scale.x = wide;
  one.ground.geometry.dispose();
  one.ground.geometry = groundShape(wide);
  one.shared.span.value = wide;
  one.group.rotation.y = Math.atan2(-out[0], -out[1]);
  const edge = (d, n) => (d < 0 ? 0 : n);
  if (out[0] === 0) one.group.position.set(middle, 0, edge(out[1], zone.height));
  else one.group.position.set(edge(out[0], zone.width), 0, middle);
  aimRays(one, road);
  one.door.position.copy(one.group.localToWorld(new THREE.Vector3(0, 0, -OUT)));
  one.passage = passage;
  one.group.visible = true;
}

export function makeRoadGlow(stage) {
  const slots = Array.from({ length: MOST }, makePassage);
  for (const one of slots) stage.scene.add(one.group, one.door);

  function clear() {
    for (const one of slots) {
      one.passage = null;
      one.group.visible = false;
      one.door.visible = false;
    }
  }

  function build(passages, zone) {
    clear();
    passages.slice(0, MOST).forEach((passage, i) => stand(slots[i], passage, zone));
  }

  function frame(t, levelOf, known, view) {
    const pixels = stage.size().h * stage.renderer.getPixelRatio() * 0.5;
    for (const one of slots.filter((slot) => slot.passage)) {
      const { cells } = one.passage;
      const hot = (Math.max(...cells.map(levelOf)) - 1) / (HOT - 1);
      one.group.visible = cells.some(known);
      one.door.visible = one.group.visible;
      one.door.rotation.set(-view.tilt * LEAN, view.yaw, 0, "YXZ");
      const ahead = awayFrom(one.passage.out, view.yaw); // 0 while the camera stands past this edge
      one.shared.strength.value = (REST + (BRIGHT - REST) * hot) * ahead;
      one.shared.time.value = t / 1000;
      one.shared.pixels.value = pixels;
    }
  }

  return { build, frame, clear };
}
