// The marks on the ground under a figure: its base (a ring that tells its side: red hostile, green friendly (the
// heroes, the companion, allies), yellow neutral; docs/SPEC.md section 8a; the party's round an arc of its health,
// health-arc.js), a second
// bright inner ring under a player's own hero, the ring of the current fighter (cream, slow beat), the speaking
// ring (bright cyan, fast beat, wider). They lie just over the ground, test depth (scenery in front hides them) and
// write none, at ORDER.marks. (A hostile's sight is a cone now, shown with Shift held: board/watch-mark.js; the
// red circle on plain hover went, docs/sight-and-sneak.md section 5.)
//
//   makeRings(scene) -> rings
//   showRings(rings, at, look, t)   at: {gx, gz, n}; look: {side, hp, max_hp, down, turn, speaking, mine, opacity}
//   disposeRings(rings)
//   RING_COLOURS                    side -> the colour of its ring

import * as THREE from "../../../vendor/three/three.module.js";
import { ORDER } from "../order.js";
import { healthArc } from "./health-arc.js";
import { pulseAt } from "./motion.js";

export const RING_COLOURS = { hero: 0x5fd47a, friend: 0x5fd47a, foe: 0xf0483a, neutral: 0xf2cf45 };

const LYING = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2);
const TURN_SHAPE = new THREE.RingGeometry(0.47, 0.54, 48).rotateX(-Math.PI / 2);
const SPEAK_SHAPE = new THREE.RingGeometry(0.56, 0.68, 48).rotateX(-Math.PI / 2);
const TURN = { colour: 0xfff1c2, period: 1300 };
const SPEAK = { colour: 0x9ff8ff, period: 650 };
const MINE_SHAPE = new THREE.RingGeometry(0.3, 0.355, 48).rotateX(-Math.PI / 2);
const MINE = { colour: 0xeaffd0 };
const LIFT = 0.006; // squares over the ground

const hex = (n) => `#${n.toString(16).padStart(6, "0")}`;

function lyingMaterial(options) {
  return new THREE.MeshBasicMaterial({
    transparent: true,
    depthTest: true,
    depthWrite: false,
    fog: false,
    ...options,
  });
}

function paintBase(rings, look) {
  const arc = healthArc(look);
  const key = [look.side, arc ? arc.fraction : "-"].join("|");
  if (key === rings.key) return;
  rings.key = key;
  const ctx = rings.canvas.getContext("2d");
  const circle = (radius, from = 0, to = Math.PI * 2) => {
    ctx.beginPath();
    ctx.arc(64, 64, radius, from, to);
  };
  ctx.clearRect(0, 0, 128, 128);
  circle(46);
  ctx.fillStyle = "rgba(14, 11, 9, 0.55)";
  ctx.fill();
  ctx.lineWidth = 7;
  ctx.strokeStyle = hex(RING_COLOURS[look.side] ?? RING_COLOURS.neutral);
  ctx.stroke();
  if (arc) {
    circle(37, -Math.PI / 2, -Math.PI / 2 + arc.fraction * Math.PI * 2);
    ctx.lineWidth = 4;
    ctx.strokeStyle = arc.colour;
    ctx.stroke();
  }
  rings.base.material.map.needsUpdate = true;
}

export function makeRings(scene) {
  const canvas = document.createElement("canvas");
  canvas.width = 128;
  canvas.height = 128;
  const map = new THREE.CanvasTexture(canvas);
  map.colorSpace = THREE.SRGBColorSpace;
  const base = new THREE.Mesh(LYING, lyingMaterial({ map }));
  const turn = new THREE.Mesh(TURN_SHAPE, lyingMaterial({ color: TURN.colour }));
  const speak = new THREE.Mesh(
    SPEAK_SHAPE,
    lyingMaterial({ color: SPEAK.colour, blending: THREE.AdditiveBlending }),
  );
  const mine = new THREE.Mesh(MINE_SHAPE, lyingMaterial({ color: MINE.colour }));
  for (const [mesh, order] of [
    [base, ORDER.marks],
    [mine, ORDER.marks + 0.05],
    [turn, ORDER.marks + 0.1],
    [speak, ORDER.marks + 0.2],
  ]) {
    mesh.renderOrder = order;
    scene.add(mesh);
  }
  return { canvas, base, turn, speak, mine, key: "" };
}

function beatRing(mesh, ring, on, at, t, opacity, grow) {
  mesh.visible = on && opacity > 0;
  if (!mesh.visible) return;
  const beat = pulseAt(t, ring.period);
  const wide = at.n * (1 + grow * (1 - beat));
  mesh.position.set(at.gx, LIFT * 2, at.gz);
  mesh.scale.set(wide, 1, wide);
  mesh.material.opacity = (0.35 + 0.65 * beat) * opacity;
}

export function showRings(rings, at, look, t) {
  paintBase(rings, look);
  rings.base.position.set(at.gx, LIFT, at.gz);
  rings.base.scale.set(at.n, 1, at.n);
  rings.base.material.opacity = look.opacity;
  rings.base.visible = look.opacity > 0;
  beatRing(rings.turn, TURN, look.turn, at, t, look.opacity, 0.1);
  beatRing(rings.speak, SPEAK, look.speaking, at, t, look.opacity, 0.18);
  rings.mine.visible = !!look.mine && look.opacity > 0;
  rings.mine.position.set(at.gx, LIFT * 1.5, at.gz);
  rings.mine.scale.set(at.n, 1, at.n);
  rings.mine.material.opacity = 0.95 * look.opacity;
}

export function disposeRings(rings) {
  for (const mesh of [rings.base, rings.turn, rings.speak, rings.mine]) {
    mesh.removeFromParent();
    mesh.material.map?.dispose();
    mesh.material.dispose();
  }
}
