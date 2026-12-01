// The burst of a caught creature (docs/SPEC.md section 6): it pops into a swirl of paper pages, in 3D, that
// fly to the Folio figure (the Grand Bestiary) when it stands on the board, else up and away. New; the old
// board flew DOM pages over the canvas.
//
//   burstPages(vfx, at, target) -> Promise    at: {x, z, h} of the creature; target() -> [x, y, z] where the
//                                             pages go in now (Folio may move), or null: they fly up and fade
//   PAGES                                     how many pages a creature bursts into

import * as THREE from "../../../vendor/three/three.module.js";
import { ORDER } from "../order.js";
import { burst, flash } from "./vfx-parts.js";
import { tex } from "./vfx-textures.js";

export const PAGES = 18;
const SWIRL = 650; // ms the pages whirl round where the creature stood
const FLY = 900; // ms each page flies home
const STAGGER = 30; // ms between one page leaving and the next
const SHEET = new THREE.PlaneGeometry(0.2, 0.27);

const rnd = (a, b) => a + Math.random() * (b - a);

function pageMesh() {
  const material = new THREE.MeshStandardMaterial({
    map: tex("page"),
    side: THREE.DoubleSide,
    roughness: 0.9,
    transparent: true,
    depthWrite: false,
  });
  const mesh = new THREE.Mesh(SHEET, material);
  mesh.renderOrder = ORDER.vfx;
  mesh.visible = false;
  return mesh;
}

function pageOf(scene, at, i) {
  const mesh = pageMesh();
  scene.add(mesh);
  return {
    mesh,
    a0: (i / PAGES) * Math.PI * 2 + rnd(-0.3, 0.3),
    reach: rnd(0.45, 0.85),
    rise: rnd(0.5, 1.2),
    spin: new THREE.Vector3(rnd(-7, 7), rnd(-7, 7), rnd(-7, 7)),
    side: rnd(-0.6, 0.6),
    leave: SWIRL + i * STAGGER,
    from: new THREE.Vector3(),
    base: new THREE.Vector3(at.x, at.h * 0.55, at.z),
  };
}

function swirlAt(p, age) {
  const f = Math.min(1, age / SWIRL);
  const a = p.a0 + f * Math.PI * 2.5;
  const r = 0.12 + p.reach * Math.sqrt(f);
  return new THREE.Vector3(p.base.x + Math.cos(a) * r, p.base.y + p.rise * f, p.base.z + Math.sin(a) * r);
}

function homeAt(p, f, goal) {
  const to = goal ? new THREE.Vector3(...goal) : p.from.clone().add(new THREE.Vector3(p.side, 4, 0));
  const at = new THREE.Vector3().lerpVectors(p.from, to, f * f * (3 - 2 * f));
  at.y += Math.sin(Math.PI * f) * 0.8;
  at.x += Math.sin(Math.PI * f) * p.side;
  return at;
}

// One page, one frame: its place, its tumble, its size and how clear it is. False once it is home.
function stepPage(p, age, dt, goal) {
  const m = p.mesh;
  m.visible = true;
  m.rotation.x += p.spin.x * dt;
  m.rotation.y += p.spin.y * dt;
  m.rotation.z += p.spin.z * dt;
  if (age < p.leave) {
    m.position.copy(swirlAt(p, age));
    m.scale.setScalar(Math.min(1, age / 120));
    p.from.copy(m.position);
    return true;
  }
  const f = (age - p.leave) / FLY;
  if (f >= 1) {
    m.visible = false;
    return false;
  }
  m.position.copy(homeAt(p, f, goal));
  m.scale.setScalar(1 - 0.7 * f);
  m.material.opacity = goal ? 1 : 1 - f;
  return true;
}

export function burstPages(vfx, at, target) {
  const scene = vfx.scene;
  const chest = [at.x, at.h * 0.55, at.z];
  vfx.add(flash(scene, chest, { color: 0xfff6dc, size: 2, ms: 420, lamp: vfx.lamp(), light: 7 }));
  const sparkle = { count: 16, texture: "spark", colors: [0xffffff, 0xfff1c2], gravity: 2 };
  vfx.add(burst(scene, chest, { ...sparkle, size: [0.08, 0.18], speed: [1.5, 3.5], life: [300, 700] }));
  const pages = Array.from({ length: PAGES }, (_, i) => pageOf(scene, at, i));
  let t0 = null;
  return new Promise((done) => {
    vfx.add({
      step(t, dt) {
        if (t0 === null) t0 = t;
        const goal = target();
        let flying = false;
        for (const p of pages) flying = stepPage(p, t - t0, dt, goal) || flying;
        return flying;
      },
      end() {
        for (const p of pages) {
          p.mesh.removeFromParent();
          p.mesh.material.dispose();
        }
        done();
      },
    });
  });
}
