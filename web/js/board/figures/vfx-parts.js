// The pieces the board's effects are made of. Each piece adds its meshes to the scene and is a part: {step(t,
// dt) -> false once it is over, end()}, stepped every frame by vfx.js (t in ms on the frame clock, dt in
// seconds). Places are [x, y, z] in squares: x east, y up, z south. Ported from the old board3d/vfx/parts.js:
// only the pieces a blow, a miss and the burst need. Light is added over the scene (additive blending): black
// is clear.
//
//   burst(scene, at, o)         particles thrown out: sparks, dust
//   flash(scene, at, o)         a bright glow that swells and fades, with a lamp that lights the models
//   lying(scene, at, o)         a flat picture on the ground that grows and fades: a shock ring, a dust ring
//   arc(scene, camera, at, o)   the crescent of a stroke, facing the camera
//   flight(scene, from, to, o)  something that flies (an arrow, a thrown pie) on an arc; o.onHit at arrival

import * as THREE from "../../../vendor/three/three.module.js";
import { ORDER } from "../order.js";
import { tex } from "./vfx-textures.js";

export const TOP = ORDER.vfx;
const LOW = ORDER.marks + 0.5;
const LYING = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2);

const rnd = (a, b) => a + Math.random() * (b - a);
const pickOf = (range) => (Array.isArray(range) ? rnd(range[0], range[1]) : range);
const toV = (p) => new THREE.Vector3(p[0], p[1], p[2]);

function glowMaterial(texture, color) {
  return new THREE.SpriteMaterial({
    map: tex(texture),
    color,
    blending: THREE.AdditiveBlending,
    transparent: true,
    depthTest: false,
    depthWrite: false,
  });
}

function drop(scene, objects) {
  for (const o of objects) {
    scene.remove(o);
    o.material?.dispose?.();
  }
}

// When a part starts: on its first frame, after its delay.
function clock(o) {
  let t0 = null;
  return (t) => {
    if (t0 === null) t0 = t + (o.delay || 0);
    return t - t0;
  };
}

function directionOf(o) {
  const a = rnd(0, Math.PI * 2);
  if (o.spread === "ring") return new THREE.Vector3(Math.cos(a), rnd(0, 0.15), Math.sin(a));
  if (o.spread === "up") return new THREE.Vector3(Math.cos(a) * 0.35, 1, Math.sin(a) * 0.35).normalize();
  return new THREE.Vector3(rnd(-1, 1), rnd(-1, 1), rnd(-1, 1)).normalize();
}

function particle(scene, at, o, colour) {
  const s = new THREE.Sprite(glowMaterial(o.texture || "glow", colour));
  s.renderOrder = TOP;
  s.visible = false;
  scene.add(s);
  return {
    s,
    pos: toV(at),
    vel: directionOf(o).multiplyScalar(pickOf(o.speed ?? [1, 2.5])),
    life: pickOf(o.life ?? [400, 800]),
    size: pickOf(o.size ?? [0.08, 0.18]),
  };
}

function moveParticle(p, o, age, dt) {
  const f = age / p.life;
  if (f >= 1) {
    p.s.visible = false;
    return false;
  }
  p.vel.y += ((o.rise || 0) - (o.gravity || 0)) * dt;
  p.vel.multiplyScalar(Math.pow(o.drag ?? 0.2, dt));
  p.pos.addScaledVector(p.vel, dt);
  p.s.position.copy(p.pos);
  const k = p.size * (1 + (o.grow || 0) * f);
  p.s.scale.set(k, k, 1);
  p.s.material.opacity = Math.min(1, f / 0.08) * Math.pow(1 - f, 1.4);
  p.s.visible = true;
  return true;
}

// o: {count, texture, colors, size, speed, life, spread: "sphere" | "up" | "ring", gravity, drag, grow, rise,
// delay}
export function burst(scene, at, o) {
  const age = clock(o);
  const colors = o.colors || [0xffffff];
  const list = Array.from({ length: o.count || 10 }, (_, i) =>
    particle(scene, at, o, colors[i % colors.length]),
  );
  return {
    step(t, dt) {
      const a = age(t);
      if (a < 0) return true;
      let alive = false;
      for (const p of list) alive = moveParticle(p, o, a, dt) || alive;
      return alive;
    },
    end: () =>
      drop(
        scene,
        list.map((p) => p.s),
      ),
  };
}

// o: {color, size, ms, texture, lamp: a PointLight of the pool or null, light: its strength, turn, delay}
export function flash(scene, at, o) {
  const age = clock(o);
  const s = new THREE.Sprite(glowMaterial(o.texture || "glow", o.color ?? 0xffffff));
  s.renderOrder = TOP;
  s.position.copy(toV(at));
  s.visible = false;
  scene.add(s);
  if (o.lamp) {
    o.lamp.position.copy(toV(at)).add(new THREE.Vector3(0, 0.4, 0));
    o.lamp.color.setHex(o.color ?? 0xffffff);
  }
  const ms = o.ms || 350;
  return {
    step(t) {
      const f = age(t) / ms;
      if (f < 0) return true;
      if (f >= 1) return false;
      const swell = f < 0.15 ? f / 0.15 : 1;
      const k = (o.size || 1) * (0.4 + 0.6 * swell) * (1 + 0.25 * f);
      s.scale.set(k, k, 1);
      s.material.opacity = f < 0.15 ? 1 : Math.pow(1 - (f - 0.15) / 0.85, 1.6);
      s.material.rotation = o.turn ? o.turn * f : 0;
      s.visible = true;
      if (o.lamp) o.lamp.intensity = (o.light ?? 6) * s.material.opacity;
      return true;
    },
    end() {
      if (o.lamp) {
        o.lamp.intensity = 0;
        o.lamp.userData.busy = false;
      }
      drop(scene, [s]);
    },
  };
}

// o: {texture, color, from, to (sizes in squares), ms, opacity, delay}
export function lying(scene, at, o) {
  const age = clock(o);
  const material = new THREE.MeshBasicMaterial({
    map: tex(o.texture || "ring"),
    color: o.color ?? 0xffffff,
    blending: THREE.AdditiveBlending,
    transparent: true,
    depthWrite: false,
  });
  const m = new THREE.Mesh(LYING, material);
  m.renderOrder = LOW;
  m.position.set(at[0], 0.03, at[2]);
  m.visible = false;
  scene.add(m);
  const ms = o.ms || 500;
  return {
    step(t) {
      const f = age(t) / ms;
      if (f < 0) return true;
      if (f >= 1) return false;
      const k = (o.from ?? 0.3) + ((o.to ?? 2) - (o.from ?? 0.3)) * (1 - Math.pow(1 - f, 2.2));
      m.scale.set(k, 1, k);
      material.opacity = (o.opacity ?? 1) * Math.min(1, f / 0.06) * (1 - f);
      m.visible = true;
      return true;
    },
    end: () => drop(scene, [m]),
  };
}

// A crescent ribbon, thin at its tail and thick and bright at its head.
function ribbon(radius, width, sweep, steps = 28) {
  const positions = [];
  const colors = [];
  const index = [];
  for (let i = 0; i <= steps; i++) {
    const f = i / steps;
    const a = -sweep / 2 + sweep * f;
    const w = width * Math.sin(Math.PI * Math.min(1, f * 1.15));
    const light = 0.15 + 0.85 * Math.pow(f, 1.1);
    for (const r of [radius - w / 2, radius + w / 2]) {
      positions.push(Math.cos(a) * r, Math.sin(a) * r, 0);
      colors.push(light, light, light);
    }
    if (i > 0) index.push(i * 2 - 2, i * 2 - 1, i * 2, i * 2 - 1, i * 2 + 1, i * 2);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  g.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
  g.setIndex(index);
  return g;
}

function ribbonMesh(radius, width, sweep, color, order) {
  const material = new THREE.MeshBasicMaterial({
    color,
    vertexColors: true,
    blending: THREE.AdditiveBlending,
    transparent: true,
    depthTest: false,
    depthWrite: false,
    side: THREE.DoubleSide,
  });
  const mesh = new THREE.Mesh(ribbon(radius, width, sweep), material);
  mesh.renderOrder = order;
  return mesh;
}

// o: {color, core, radius, width, sweep, roll (the stroke's slant on screen), ms, delay}
export function arc(scene, camera, at, o) {
  const age = clock(o);
  const radius = o.radius ?? 0.6;
  const sweep = o.sweep ?? 2.4;
  const outer = ribbonMesh(radius, (o.width ?? 0.24) * 2, sweep, o.color ?? 0xffb84a, TOP);
  const inner = ribbonMesh(radius, o.width ?? 0.24, sweep, o.core ?? 0xffffff, TOP + 0.1);
  const group = new THREE.Group();
  group.add(outer, inner);
  group.position.copy(toV(at));
  group.visible = false;
  scene.add(group);
  const ms = o.ms || 420;
  const steps = inner.geometry.index.count;
  return {
    step(t) {
      const f = age(t) / ms;
      if (f < 0) return true;
      if (f >= 1) return false;
      group.quaternion.copy(camera.quaternion);
      group.rotateZ(o.roll || 0);
      const shown = Math.ceil((steps / 6) * Math.min(1, f / 0.22)) * 6; // the stroke sweeps in
      inner.geometry.setDrawRange(0, shown);
      outer.geometry.setDrawRange(0, shown);
      group.scale.setScalar(1 + 0.18 * f);
      const left = f < 0.22 ? 1 : 1 - (f - 0.22) / 0.78;
      inner.material.opacity = left;
      outer.material.opacity = 0.95 * left;
      group.visible = true;
      return true;
    },
    end() {
      scene.remove(group);
      for (const m of [outer, inner]) {
        m.geometry.dispose();
        m.material.dispose();
      }
    },
  };
}

// o: {ms, lift (squares the way rises at its middle), thing (an Object3D that flies: an arrow, a pie), spin,
//     onHit(), delay}. The thing is the caller's: flight only moves it and removes it at the end.
export function flight(scene, from, to, o) {
  const age = clock(o);
  const a = toV(from);
  const b = toV(to);
  const thing = o.thing;
  thing.visible = false;
  scene.add(thing);
  const ms = o.ms || 450;
  let hit = false;
  const where = (f) => {
    const p = new THREE.Vector3().lerpVectors(a, b, f);
    p.y += (o.lift || 0) * Math.sin(Math.PI * f);
    return p;
  };
  return {
    step(t) {
      const f = age(t) / ms;
      if (f < 0) return true;
      if (f >= 1) {
        if (!hit) o.onHit?.();
        hit = true;
        return false;
      }
      thing.position.copy(where(f));
      if (o.spin) thing.rotation.y = o.spin * f;
      else thing.lookAt(where(Math.min(1, f + 0.02)));
      thing.visible = true;
      return true;
    },
    end() {
      if (!hit) o.onHit?.();
      hit = true;
      scene.remove(thing);
    },
  };
}
