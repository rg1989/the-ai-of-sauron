// The diorama: a zone's standing scenery on the board (ported from the old diorama/index.js on one path: no
// painting or tile fallback, no fog, no quality switch). The ground stays the board's own plane (ground.js); this
// module builds what stands on it from the kit: houses, rock and chasm, set pieces, the models of the tiles and the
// painted cards, and lights it with the zone's preset (or its own light over one: lighting.js). Anything the zone names that the kit lacks is an error.
//
//   makeDiorama(stage, ground, light, {post}) -> diorama
//   load(zone, index) -> Promise<bool>   false when another zone was asked for meanwhile; rejects on a missing asset
//   clear()
//   setOpen(heroCells)                   a building opens while a hero stands inside it
//   setDoors(openCells)                  the zone's doors on these cells stand open, the others shut; a door no
//                                        name of the zone reaches always stands open (door-states.js)
//   frame(t, view)
//   pickables() -> {buildings, doors, rock, sets}   pointer boxes (ray.js), each {x0, x1, z0, z1, top, cell, ...},
//                                        without the pieces a close camera has taken away (cut-view.js)
//   card(view, size, px, py) -> {x, y, piece, depth} | null
//   point(cell)                          the thing on this square is under the pointer: its door or card lights
//   hover(found)                         hints.js hintOf's {kind, cell} under the pointer, or null: a door's crack
//                                        light grows, a way out glows from its shaft, a thing gets a warm light
//   doorOf(cell) -> {open, locked, hidden} | null   the state of the door on that square
//   ringExits() -> []                    no way out keeps a ring mark: each is light in the scene (glows.js)
//   topAt(cell) -> how high the set piece standing on that square reaches, or null
//   active() -> a scene stands; scene() -> {zone, plan, preset, open}

import { makeCutouts } from "./cutouts.js";
import { makeCutView } from "./cut-view.js";
import { makeGlows } from "./glows.js";
import { makeRoadGlow, roadsOf } from "./road-glow.js";
import { doorStates } from "./door-states.js";
import { makeHouses } from "./houses.js";
import { indoorBytes } from "./indoors.js";
import { lightingOf } from "./lighting.js";
import { recipeIds } from "./kit.js";
import { loadPictures, loadRecipes } from "./kit-files.js";
import { openIds } from "./open.js";
import { scenePlan } from "./plan.js";
import { makePost } from "./post.js";
import { makeRooms } from "./rooms.js";
import { wayLamp } from "./way-lamp.js";
import { loadBlockSets, loadSets } from "./set-files.js";
import { makeSetPieces } from "./set-pieces.js";
import { shaftsOf } from "./shafts.js";
import { makeTerrain } from "./terrain.js";
import { bricks } from "./textures.js";
import { cellsOfNames } from "./tiles.js";

const STILL = !!globalThis.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
const HAZE_KEEP = 0.55; // past the zone's edge: the haze, darker; the ground and the cards melt into it (fog.js)

// The colour past the edge of the zone: the haze, darkened. The ground and the cards melt into the same colour
// (hazeOf), so no line shows where the ground ends.
export function backdropOf(haze) {
  const dark = (shift) => Math.round(((haze >> shift) & 255) * HAZE_KEEP);
  return (dark(16) << 16) | (dark(8) << 8) | dark(0);
}

// The same colour as 0 to 1 a channel (sRGB), for the ground's edge haze.
export const hazeOf = (haze) => [16, 8, 0].map((shift) => ((backdropOf(haze) >> shift) & 255) / 255);

function kitOf(index, textures, brick, bright) {
  return {
    bright,
    texture: (id) => textures.get(id),
    px: (id) => index.pieces[id].px,
    piece: (id) => index.pieces[id],
    has: (id) => textures.has(id),
    bricks: brick,
  };
}

// Everything a zone's scenery needs before a mesh is made: its plan, its sets (and those of the 3D forms of the
// pieces that are not plants, solids.js) and its paintings.
async function prepare(stage, zone, index) {
  const block = zone.diorama;
  const recipes = await loadRecipes(recipeIds(block));
  const { sets, placed } = await loadBlockSets(block);
  const made = scenePlan(zone, { index, recipes, sets, placed });
  const more = await loadSets(made.singles.map((single) => single.set).filter(Boolean));
  more.forEach((set, id) => sets.set(id, set));
  const anisotropy = stage.renderer.capabilities.getMaxAnisotropy();
  const pieces = [...made.pieces, ...paintsOf(sets)];
  return { made, sets, textures: await loadPictures(index, pieces, anisotropy) };
}

// The kit paintings the sets' parts are painted with (paint.js).
function paintsOf(sets) {
  const ids = [];
  for (const set of sets.values()) {
    for (const part of set.parts) ids.push(part.paint, part.picture, ...Object.values(part.paints || {}));
  }
  return ids.filter(Boolean);
}

function sceneOf(zone, made, sets) {
  const preset = lightingOf({ lighting: zone.diorama.lighting, tint: zone.tint }); // a preset, or the zone's own over one
  const exits = cellsOfNames(zone.exits);
  return {
    zone,
    plan: made,
    rooms: makeRooms(made.plans),
    preset,
    exits,
    open: new Set(),
    shafts: shaftsOf(exits, made, sets),
  };
}

// Put a light on everything: the lit houses and models, the unlit ground and cards, the backdrop.
function wear(preset, { parts, stage, ground, light, post }) {
  light.apply(preset);
  ground.setLook({
    tint: preset.ground.map((k, i) => k * preset.seen[i]),
    linear: !!post,
    haze: hazeOf(preset.haze),
  });
  stage.setBackdrop(backdropOf(preset.haze));
  parts.cutouts.light(preset, parts.houses.boxes());
  parts.terrain.light(preset);
  parts.houses.lamps(preset.lamps);
  parts.sets.lamps(preset.lamps);
}

// Every frame: the houses, the flames, the drift under a drop, the cards turned to the camera, the room light (of
// the open buildings and of those with a door standing open).
function move(t, view, scene, { parts, ground, post, stage, cut }) {
  cut.frame(stage, view); // a close camera takes away what stands between it and its look point, whole
  const eye = stage.camera.position;
  const sunk = parts.terrain.sink([eye.x, eye.y, eye.z], [view.x, view.y], t); // the rock in the way sinks
  for (const part of [parts.sets, parts.cutouts, parts.glows]) part.withRock(sunk); // what stands on it goes with it
  parts.houses.cutBy(cut.cuts);
  parts.sets.cutBy(cut.cuts, t);
  parts.cutouts.cutBy(cut.cuts);
  parts.sets.setOpen(new Set([...scene.open, ...parts.houses.cutIds()])); // a mill's sails go with its roof
  parts.houses.frame(t, view.yaw);
  parts.sets.sinkWith(parts.houses.wallSunk); // a bookcase or a hearth against a sunk wall goes with it
  parts.cutouts.sinkWith(parts.houses.wallSunk); // and the flowers of a planter on it
  parts.glows.frame(t, STILL);
  parts.sets.frame(t, STILL);
  parts.terrain.frame(t);
  parts.cutouts.face(view.yaw, view.tilt);
  ground.setEye(view.yaw); // past the edge on the camera's side the land melts into the haze sooner (fog.js)
  const { preset, open, exits } = scene;
  const flames = parts.sets.flames();
  const lit = new Set([...open, ...parts.houses.ajar()]); // a room shows, lit, through an open door too
  const known = ([x, y]) => ground.fogAt(x + 0.5, y + 0.5).known > 0.5; // a way out shows once known
  const ways = exits.filter(known).map((cell) => wayLamp(cell, scene, parts.glows.exitLevel(cell)));
  parts.roads.frame(t, parts.glows.exitLevel, known, view); // light from a door up a road off the map
  const thing = parts.glows.thingLamp(); // the thing under the pointer glows from within
  if (thing) ways.push(thing);
  // a glow (a crystal, a glow mushroom) lights round it only while its square is in sight: in the fog it is dark
  const sighted = (glow) => ground.fogAt(glow.x, glow.z).seen > 0.35;
  const glows = [...parts.sets.glows(), ...parts.cutouts.glows()].filter(sighted);
  const daylight = parts.houses.daylight();
  const now = {
    doors: parts.houses.doorLights(), // the door under the pointer lights the floor by it, from inside too
    flames,
    daylight,
    open: lit,
    exits: ways,
    preset,
    still: STILL,
    glows,
    look: [view.x, view.y],
  };
  ground.setRoom(preset.indoor, scene.rooms.lamps(t, now), preset.indoorFill, preset.figureFill);
  post?.apply(preset.post, view.tilt);
}

function makeParts(stage, ground) {
  const sets = makeSetPieces(stage.scene, ground.room);
  sets.fog(ground.fogAt);
  return {
    houses: makeHouses(stage.scene, ground.room),
    cutouts: makeCutouts(stage.scene, ground.room),
    terrain: makeTerrain(stage.scene, ground),
    sets,
    glows: makeGlows(stage.scene, ground.room),
    roads: makeRoadGlow(stage),
  };
}

// Where things stand on the top of the rock (no lump of the rock's top there).
function onTheRock(made) {
  const sets = made.placed.filter((one) => (one.up || 0) > 0).map((one) => one.at);
  const cards = (made.cards || []).filter((one) => (one.up || 0) > 0).map((one) => [one.x, one.z]);
  return [...sets, ...cards];
}

async function buildParts(parts, zone, kit, { made, sets, textures }) {
  parts.houses.build(made.plans, kit);
  parts.terrain.build(zone, made.parts, kit, onTheRock(made));
  parts.cutouts.build(made.cards, kit);
  const rockTall = made.parts.rock?.recipe.walls.tall || 0;
  await parts.sets.build(made.placed, sets, made.singles, textures, rockTall);
}

// What the pointer asks of the scenery: the light of what it is on, a door's state, how high a set reaches, and the
// ways out that keep their mark on the ground.
function pointerOf(parts) {
  function topAt(cell) {
    const tops = parts.sets.columns().filter((box) => box.cell?.[0] === cell[0] && box.cell?.[1] === cell[1]);
    return tops.length ? Math.max(...tops.map((box) => box.top)) : null;
  }
  function hover(found) {
    parts.houses.point(found?.kind === "door" ? found.cell.join() : "");
    const locked = found?.kind === "door" && /locked/.test(found.hint);
    parts.glows.hover(found ? { ...found, top: topAt(found.cell), locked } : null);
  }
  // No way out wears a ring of fire any more (the owner: never a UI ring or a floating sprite): each one is light in
  // the scene, its lamp on the ground (rooms.js), stronger under the pointer (glows.js exitLevel).
  const ringExits = () => [];
  return { hover, topAt, ringExits, doorOf: (cell) => parts.houses.doorState(cell) };
}

// The pointer's boxes; it passes through what a close camera has taken away (houses and sets leave those out).
const pickablesOf = (parts) => ({
  buildings: parts.houses.columns(),
  doors: parts.houses.leaves(),
  rock: parts.terrain.columns(),
  sets: parts.sets.columns(),
});

function dioramaDispose(clear, post, brick) {
  clear();
  post?.dispose();
  brick?.dispose?.();
}

export function makeDiorama(stage, ground, light, { post: withPost = true } = {}) {
  const parts = makeParts(stage, ground);
  const post = withPost ? makePost(stage.renderer) : null;
  const all = { parts, stage, ground, light, post, cut: makeCutView() };
  const brick = bricks();
  let wanted = null;
  let scene = null; // {zone, plan, rooms, preset, exits, open}

  async function load(zone, index) {
    wanted = zone.id;
    clear();
    const prepared = await prepare(stage, zone, index);
    if (wanted !== zone.id) return false;
    const kit = kitOf(index, prepared.textures, brick, zone.diorama.bright || 1);
    await buildParts(parts, zone, kit, prepared);
    if (wanted !== zone.id) return false;
    const { made } = prepared;
    ground.setIndoor(indoorBytes(made.plans, zone.width, zone.height));
    scene = sceneOf(zone, made, prepared.sets);
    wear(scene.preset, all);
    stage.setPost(all.post);
    parts.houses.setDoors(doorStates(zone, []));
    parts.glows.build(scene.shafts, kit.texture("wall-stone") || null);
    parts.roads.build(roadsOf(scene.exits, scene.shafts, zone), zone);
    parts.terrain.hold(scene.shafts.filter((one) => !one.shaft.down).map((one) => one.shaft.at));
    return true;
  }

  function clear() {
    scene = null;
    Object.values(parts).forEach((part) => part.clear());
    ground.setIndoor(null);
    ground.setRoom();
    stage.setPost(null);
  }

  function setOpen(heroCells) {
    if (!scene) return;
    scene.open = openIds(scene.plan.buildings, heroCells);
    parts.houses.setOpen(scene.open);
    parts.sets.setOpen(scene.open);
  }

  const point = (cell) => {
    parts.houses.point(cell ? cell.join() : "");
    parts.cutouts.point(cell);
  };

  return {
    load,
    clear,
    dispose: () => dioramaDispose(clear, post, brick),
    setOpen,
    setDoors: (openCells) => scene && parts.houses.setDoors(doorStates(scene.zone, openCells)),
    knock: (cells, t) => parts.houses.knock(cells, t),
    frame: (t, view) => scene && move(t, view, scene, all),
    pickables: () => pickablesOf(parts),
    card: (view, size, px, py) => (scene ? parts.cutouts.pick(view, size, px, py) : null),
    point,
    ...pointerOf(parts),
    active: () => !!scene,
    scene: () => scene,
  };
}
