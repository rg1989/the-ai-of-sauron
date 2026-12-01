// A thing in flight to its target (docs/weapons.md sections 3 and 4): an arrow flat and fast, a thrown weapon end
// over end or point first, a pie spinning flat, each with speed lines behind it. The attack cue does not know
// whether the blow hits: the flight tells the attack cue it is nearly there (the cue ends), and the hit or the
// miss cue that follows takes the flight by its target and says how it ends: a hit meets the target, a miss
// curves on past it into the ground. With no word in time it flies past.
//
//   launch(vfx, o) -> Promise   resolved when the thing is nearly at the target (the attack cue's end)
//     o: {thing, kind: "arrow" | "copy" | "pie", spin: "point" | "tumble" | "flat", from, to (where it meets the
//         target), past (where a miss lands), speed (squares a second), lift, target (id), by (id)}
//   takeFlight(vfx, target) -> flight | null     flight.land(outcome, body) -> Promise<{outcome, at, heading}>
//                                                resolved when it meets the target or the ground; body: the
//                                                target's body (a hit arrow stays in it, on its nearest bone)
//   (what the thing does after: thing-rest.js)

import * as THREE from "../../../vendor/three/three.module.js";
import { flightMs, headingOf, lengthOf, pointOf, trailLength, turnedWay, wayOf } from "./flight-path.js";
import { afterFlight } from "./thing-rest.js";
import { dropQuad, fadeQuad, screenRoll, toonQuad } from "./toon-parts.js";
import { toonTex } from "./toon-textures.js";
import { playClock } from "../../play/clock.js";

const NEAR = 0.72; // of the way: the attack cue ends here, the hit or miss cue then decides the end
const HOLD = 900; // ms it waits where it meets the target for that word, then flies past
const SPIN = 15; // radians a second, a thing thrown end over end
const flights = new WeakMap(); // vfx -> Map(target id -> flight)
const v = new THREE.Vector3();
const seen = new THREE.Quaternion();

function flightsOf(vfx) {
  if (!flights.has(vfx)) flights.set(vfx, new Map());
  return flights.get(vfx);
}

export function takeFlight(vfx, target) {
  const map = flightsOf(vfx);
  const flight = map.get(target) || null;
  map.delete(target);
  return flight;
}

function orient(thing, spin, at, heading, seconds) {
  thing.position.set(...at);
  if (spin === "flat") {
    thing.rotation.set(0, seconds * SPIN * 0.8, 0);
    return;
  }
  thing.lookAt(v.set(at[0] + heading[0], at[1] + heading[1], at[2] + heading[2]));
  if (spin === "tumble") thing.rotateX(-seconds * SPIN);
}

// How much of a flight along `heading` the screen shows: 1 across the view, 0 straight at the camera or away.
function acrossOf(camera, heading) {
  const n = Math.hypot(...heading) || 1;
  v.set(heading[0] / n, heading[1] / n, heading[2] / n).applyQuaternion(
    seen.copy(camera.quaternion).invert(),
  );
  return Math.hypot(v.x, v.y);
}

// The speed lines behind the thing, along its flight as the screen shows it: they grow from where it left the
// hand, and a flight seen end on has none.
function placeTrail(trail, camera, at, heading, o) {
  const across = acrossOf(camera, heading);
  const flown = Math.hypot(at[0] - o.from[0], at[1] - o.from[1], at[2] - o.from[2]);
  const long = trailLength(o.speed, flown, across);
  trail.visible = long > 0.02;
  if (!trail.visible) return;
  const n = Math.hypot(...heading) || 1;
  const back = heading.map((x) => ((x / n) * long * 0.62) / across);
  trail.position.set(at[0] - back[0], at[1] - back[1], at[2] - back[2]);
  trail.quaternion.copy(camera.quaternion);
  trail.rotateZ(screenRoll(camera, heading));
  trail.scale.set(long, Math.max(long, 0.5) * 0.42, 1);
  fadeQuad(trail, 0.9);
}

function makeFlight(vfx, o, near) {
  const trail = toonQuad(toonTex("whoosh").texture);
  vfx.scene.add(trail);
  vfx.scene.add(o.thing);
  o.thing.visible = false;
  const s = { way: wayOf(o.from, o.to, o.lift || 0), t0: null, ms: 0, phase: "fly", outcome: null, last: 0 };
  s.ms = flightMs(lengthOf(s.way), o.speed);
  const landers = [];
  const flight = {
    land(outcome, body = null) {
      s.outcome = outcome;
      s.body = body;
      if (outcome === "miss" && s.phase === "fly") turnPast(s.last);
      return new Promise((done) => landers.push(done));
    },
  };
  function turnPast(t) {
    const f = s.t0 === null ? 0 : Math.min(1, (t - s.t0) / s.ms);
    const at = pointOf(s.way, f);
    s.way = turnedWay(at, headingOf(s.way, f), o.past);
    s.t0 = t;
    s.ms = flightMs(lengthOf(s.way), o.speed * 0.85, 90);
    s.phase = "past";
  }
  function arrive(outcome, t) {
    s.phase = "done";
    if (flightsOf(vfx).get(o.target) === flight) flightsOf(vfx).delete(o.target);
    const heading = headingOf(s.way, 1);
    const at = pointOf(s.way, 1);
    landers.forEach((done) => done({ outcome, at, heading }));
    afterFlight(vfx, o, { outcome, at, heading, t, body: s.body });
    return false;
  }
  function show(t) {
    const part = Math.min(1, (t - s.t0) / s.ms);
    const at = pointOf(s.way, part);
    const heading = headingOf(s.way, part);
    orient(o.thing, o.spin, at, heading, (t - o.born) / 1000);
    o.thing.visible = true;
    placeTrail(trail, vfx.camera, at, heading, o);
    return true;
  }
  function flying(t) {
    const f = (t - s.t0) / s.ms;
    if (f >= NEAR) near();
    if (f < 1) return;
    s.phase = "hold";
    s.holdStart = t;
  }
  // Flying to the target; waiting there for the word; flying on past it.
  const step = (t) => {
    if (s.t0 === null) s.t0 = t;
    s.last = t;
    if (s.phase === "fly") flying(t);
    if (s.phase === "hold" && s.outcome === "hit") return arrive("hit", t);
    if (s.phase === "hold" && (s.outcome === "miss" || t - s.holdStart > HOLD)) turnPast(t);
    if (s.phase === "past" && (t - s.t0) / s.ms >= 1) return arrive("miss", t);
    return show(t);
  };
  return { flight, step, end: () => dropQuad(vfx.scene, trail) };
}

export function launch(vfx, o) {
  return new Promise((near) => {
    let told = false;
    const made = makeFlight(vfx, { ...o, born: playClock.now() }, () => {
      if (!told) near();
      told = true;
    });
    flightsOf(vfx).set(o.target, made.flight);
    vfx.add({
      step: made.step,
      end() {
        made.end();
        if (!told) near();
        told = true;
      },
    });
  });
}
