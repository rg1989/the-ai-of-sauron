// The light of the things the players can use, as real light in the scene: never a glow drawn over solid things,
// never a ring or a floating sprite. A way out glows like a portal to the next zone, softly at rest and three and a
// half times more while the pointer is on it:
//   - a shaft going down (the old well, set "shaft": {"down": true}): a real dark shaft under the rim (shaft.js) with
//     a cold light rising from deep inside, and a point light in its mouth that lights the rim's inner lip and the
//     underside of its roof; the cobbles round it take the exit's lamp (exitLevel)
//   - a shaft going up (the ladder to the well): a point light in its stone collar, and daylight falling down it in
//     a golden beam onto the floor at the ladder's foot
//   - a road off the map: its lamp on the ground (exitLevel) and a door of light up the road (road-glow.js)
// A named thing under the pointer gets a soft warm light from above and in front of it. (A door answers with the
// light behind its leaf: houses.js point.) A fixed set of lights, so no shader changes while the pointer moves.
//
//   makeGlows(scene, room) -> {build(shafts, painting), hover(found), frame(t, still), exitLevel(cell), thingLamp(),
//     clear(), withRock(view)}   thingLamp() -> a lamp {x, y, level, tone, high, reach} within the thing under the
//     pointer, or null; withRock(view): a shaft's mouth up in the rock goes down with the collar where the rock
//     sinks (terrain.js sink's view), its beam fades
//     shafts: [{cell, at: [x, z], shaft: {down?, radius, deep, high}}] in squares (diorama/index.js shaftsOf);
//     painting: the stone painting of a shaft's wall, or null; found: hints.js hintOf's {kind, cell, top?}
//     exitLevel(cell) -> how strong the light of the way out on that square is now (1 at rest)

import * as THREE from "../../../vendor/three/three.module.js";
import { makeBeam, makeMouth, placeBeam, putMouth, shineBeam } from "./beam.js";
import { makeShaft } from "./shaft.js";
import { sunkHeight, sunkness } from "./rock-sink.js";

const SHAFTS = 2; // ways out with a shaft in one zone, at most
const COLD = 0x8cc4ff;
const DAY = 0xffe2b4; // sunlight from far up the shaft: warm and golden, never a cold grey
const WARM = 0xffe8cc; // a soft warm white: it brightens a thing without changing its colour
const COOL = 0xa8c8ff; // behind a locked gate
const HOT = 3.5; // the light of a way out under the pointer, against 1 at rest
const MOUTH = 1.1; // the point light in a shaft's mouth at rest
const MOUTH_REACH = 2.6;
const THING = 1.5; // the light on a thing under the pointer
const THING_REACH = 3.6;
const THING_HIGH = 1.5; // squares over the top of the thing
const THING_LAMP = 1.35; // the lamp within a thing under the pointer (a way out's lamp at rest is 1)
const THING_LAMP_REACH = 2.2;
const RAMP_MS = 220;

const toward = (now, target, step) =>
  now < target ? Math.min(target, now + step) : Math.max(target, now - step);
const same = (a, b) => !!a && !!b && a[0] === b[0] && a[1] === b[1];

function shaftSlot(room) {
  const light = new THREE.PointLight(COLD, 0, MOUTH_REACH, 1.3);
  const parts = { beam: makeBeam(room), mouth: makeMouth(room) };
  return { light, ...parts, pit: null, cell: null, spec: null, now: 1, room, sunk: 0 };
}

// A shaft's own parts: its pit (going down) or its beam (going up), and the light in its mouth.
function place(one, { cell, shaft }, scene, painting) {
  const at = shaft.at;
  one.cell = cell;
  one.spec = shaft;
  one.now = 1;
  one.sunk = 0;
  if (shaft.down) {
    one.pit = makeShaft({ at, radius: shaft.radius, deep: shaft.deep }, painting, one.room);
    scene.add(one.pit.group);
    one.light.color.setHex(COLD);
    one.light.position.set(at[0], 0.2, at[1]); // just under the rim's lip: it lights the inner stones and the lip
    return;
  }
  const [fx, fz] = shaft.foot || at;
  one.light.color.setHex(DAY);
  one.light.position.set(at[0], shaft.high - 0.3, at[1]);
  // the light runs from the collar down to the floor at the ladder's foot, and the sky shows in the collar's mouth
  placeBeam(one.beam, new THREE.Vector3(at[0], shaft.high, at[1]), new THREE.Vector3(fx, 0, fz));
  putMouth(one.mouth, at, shaft.radius * 1.02, shaft.high + 0.03);
}

// A shaft's light at that level (1 at rest).
function shine(one, level, t) {
  one.now = level;
  const hot = (level - 1) / (HOT - 1); // 0 at rest, 1 under the pointer
  // a well: dark at rest but for its bottom, the cold light welling up to its rim under the pointer
  one.light.intensity = one.pit ? MOUTH * (0.3 + 4.5 * hot) : MOUTH * level;
  one.light.distance = MOUTH_REACH * (0.8 + 0.2 * level);
  one.pit?.setGlow(1 + hot);
  const wide = 1 + (0.3 * (level - 1)) / (HOT - 1); // under the pointer the light spreads wider on the floor
  const fade = 1 - one.sunk; // the beam goes as the rock round its top sinks
  shineBeam(one.beam, (0.1 + 0.11 * level) * fade, wide, t); // subtle dusty light at rest, stronger under the pointer
  one.beam.visible = !!one.cell && !one.pit && fade > 0.02;
  one.mouth.material.uniforms.level.value = level;
}

// The light on a named thing under the pointer, or behind a gate a set stands for (cool when it is locked); false
// when the thing under the pointer takes none.
function lightThing(thing, next) {
  const gate = next?.kind === "door" && next.top !== null && next.top !== undefined;
  if (next?.kind !== "object" && !gate) return false;
  thing.light.color.setHex(gate && next.locked ? COOL : WARM);
  const behind = gate ? -0.7 : 0.4; // a gate is lit from behind, a thing from above and a little in front
  thing.light.position.set(next.cell[0] + 0.5, (next.top ?? 0.8) + THING_HIGH, next.cell[1] + 0.5 + behind);
  return true;
}

// A shaft going up through the rock sinks with it where the rock sinks out of the camera's way (rock-sink.js): its
// mouth and its light go down with the collar (it is pressed down with the rock's face, set-stand.js), and its beam
// of daylight fades, so no light hangs in the air over a sunk rock.
function mouthsWithRock(shafts, view) {
  for (const one of shafts) {
    if (!one.cell || one.pit) continue;
    const sunk = view.level > 0 ? sunkness(view, one.spec.at[0], one.spec.at[1]) : 0;
    if (sunk === one.sunk) continue;
    one.sunk = sunk;
    const down = (y) => (view.tall > 0 ? sunkHeight(y, sunk, view.tall) : y);
    const [x, z] = one.spec.at;
    one.mouth.position.y = down(one.spec.high + 0.03);
    one.light.position.y = down(one.spec.high - 0.3);
    one.beam.material.uniforms.top.value.set(x, down(one.spec.high), z);
  }
}

export function makeGlows(scene, room = null) {
  const shafts = Array.from({ length: SHAFTS }, () => shaftSlot(room));
  const thing = { light: new THREE.PointLight(WARM, 0, THING_REACH, 1.2), now: 0, on: false };
  for (const one of shafts) scene.add(one.light, one.beam, one.mouth);
  scene.add(thing.light);
  const exits = { cell: null, now: 1 }; // the road under the pointer
  let found = null;
  let last = 0;

  function clear() {
    for (const one of shafts) {
      one.cell = null;
      one.light.intensity = 0;
      one.beam.visible = false;
      one.mouth.visible = false;
      one.pit?.dispose();
      one.pit = null;
    }
    thing.light.intensity = 0;
    thing.on = false;
    found = null;
    exits.cell = null;
  }

  function build(list, painting = null) {
    clear();
    list.slice(0, SHAFTS).forEach((entry, i) => place(shafts[i], entry, scene, painting));
  }

  function hover(next) {
    found = next;
    if (next?.kind === "exit") exits.cell = next.cell;
    thing.on = lightThing(thing, next);
  }

  function frame(t, still) {
    const dt = Math.min(100, Math.max(0, t - last));
    last = t;
    const step = still ? Infinity : ((HOT - 1) * dt) / RAMP_MS;
    const pointed = found?.kind === "exit" ? found.cell : null;
    for (const one of shafts.filter((slot) => slot.cell))
      shine(one, toward(one.now, same(pointed, one.cell) ? HOT : 1, step), t);
    exits.now = toward(exits.now, pointed ? HOT : 1, step);
    if (!pointed && exits.now === 1) exits.cell = null;
    thing.now = toward(thing.now, thing.on ? THING : 0, still ? Infinity : (THING * dt) / RAMP_MS);
    thing.light.intensity = thing.now;
  }

  // The thing under the pointer glows from within: a lamp in it lights it and the ground round it (rooms.js), in
  // the light of the day too; a gate's leaks from behind it.
  function thingLamp() {
    if (thing.now < 0.01 || !found?.cell) return null;
    const gate = found.kind === "door";
    const [x, y] = found.cell; // a gate's light lies on the ground under it, on both sides
    const high = gate ? 0.15 : Math.max(0.3, (found.top ?? 0.8) * 0.55);
    const tone = gate && found.locked ? "cool" : "warm";
    return { x, y, level: (thing.now / THING) * THING_LAMP, tone, high, reach: THING_LAMP_REACH };
  }

  function exitLevel(cell) {
    const shaft = shafts.find((one) => same(one.cell, cell));
    if (shaft) return shaft.now;
    return same(exits.cell, cell) ? exits.now : 1;
  }

  const withRock = (view) => mouthsWithRock(shafts, view);
  return { build, hover, frame, exitLevel, thingLamp, clear, withRock };
}
