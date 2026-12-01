// The critters of the board (docs/decisions.md section 7): rats and frogs that live on it, drawn and moved by each
// screen. They are decoration, not figures: no state, no hover, no pick, they never block a square. Every screen
// places them from the same seed (the game id and the zone) and moves them on the wall clock (life.js), so both
// screens show the same critters doing about the same thing. Within 3 squares of a hero each one flees; they all
// hide while a fight is on.
//
//   makeCritters(stage, {heroes}) -> critters
//     stage: the board's stage ({scene, onFrame, room}); heroes() -> [[x, z]]: where the heroes stand now, in
//     squares (a square's middle is x + 0.5), as the figures draw them mid-walk
//   critters.show(state, zone) -> Promise   the snapshot and the zone file the board shows (its `critters`); a new
//                                           game or zone places them again
//   critters.list() -> [{id, kind, x, z, moving, shown}]   for checks (play/probe.js); shown: false in a fight
//   critters.errors() -> [text]             a catalogue or a model that did not load
//   critters.dispose()

import * as THREE from "../../../vendor/three/three.module.js";
import { loadKind, makeBody } from "./body.js";
import { groundOf } from "./ground.js";
import { poseAt, startLife, stepLife } from "./life.js";
import { placeCritters, seedOf } from "./place.js";
import { playClock } from "../../play/clock.js";

const CATALOG = "/content/catalog/critters.json";

async function fetchCatalog() {
  const reply = await fetch(CATALOG);
  if (!reply.ok) throw new Error(`the critters' catalogue ${CATALOG} did not load (${reply.status})`);
  return reply.json();
}

const clock = () => Date.now() / 1000; // the same on every screen

// Each frame: every critter flees or goes on with its life, and its body takes its pose.
function frame(living, group, opts, dt) {
  // ponytail: a pause holds every critter where it stands; on release each takes its wall-clock pose again (a
  // small jump), which keeps both screens alike. Add a paused-time offset if the jump ever shows.
  if (!living.length || !group.visible || playClock.held()) return;
  const now = clock();
  const heroes = opts.heroes ? opts.heroes() : [];
  for (const { critter, ground, body } of living) {
    stepLife(critter, ground, heroes, now);
    body.place(poseAt(critter, now), dt / 1000);
  }
}

function listOf(living, shown) {
  const now = clock();
  return living.map(({ critter }) => {
    const pose = poseAt(critter, now);
    return { id: critter.id, kind: critter.kind, x: pose.x, z: pose.z, moving: pose.moving, shown };
  });
}

export function makeCritters(stage, opts = {}) {
  const group = new THREE.Group();
  group.name = "critters";
  stage.scene.add(group);
  const errors = [];
  let catalog = null;
  let shown = ""; // the game and zone placed now
  let living = []; // {critter, ground, body}

  function clear() {
    for (const one of living) {
      group.remove(one.body.root);
      one.body.dispose();
    }
    living = [];
  }

  async function build(key, state, zone) {
    if (!catalog) {
      catalog = fetchCatalog().catch((err) => {
        catalog = null;
        throw err;
      });
    }
    const kinds = await catalog;
    const placed = placeCritters(zone, kinds, seedOf(key), state.map?.blocked || []);
    const names = [...new Set(placed.map((c) => c.kind))];
    const templates = await Promise.all(names.map((kind) => loadKind(kind, kinds[kind])));
    if (key !== shown) return; // another game or zone came meanwhile
    const byKind = Object.fromEntries(names.map((kind, i) => [kind, templates[i]]));
    const now = clock();
    for (const critter of placed) {
      const ground = groundOf(zone, kinds[critter.kind], state.map?.blocked || []);
      const body = makeBody(byKind[critter.kind], stage.room);
      startLife(critter, now);
      group.add(body.root);
      living.push({ critter, ground, body });
    }
  }

  async function show(state, zone) {
    group.visible = !state.fight;
    if (!zone || zone.id !== state.zone || !state.game) return;
    const key = `${state.game}/${state.zone}`;
    if (key === shown) return;
    shown = key;
    clear();
    if (!zone.critters) return;
    try {
      await build(key, state, zone);
    } catch (error) {
      errors.push(`critters: ${error.message}`);
      console.error("The critters could not start.", error);
    }
  }

  const off = stage.onFrame((t, dt) => frame(living, group, opts, dt));

  function dispose() {
    off();
    clear();
    stage.scene.remove(group);
  }

  return { show, list: () => listOf(living, group.visible), errors: () => errors.slice(), dispose };
}
