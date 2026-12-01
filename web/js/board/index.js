// The board without figures: a zone's painted ground, its grid and marks, its 3D scenery from the kit (houses that
// open while a hero is inside, rock and chasm, CC0 set pieces, painted plant cards), the zone's light, and the
// camera of this screen. The figures are another module's: it adds its meshes to stage.scene, runs on
// stage.onFrame and may add a picker (addPick). One path only: a missing zone, painting, piece, set or model makes
// load() reject with an error that names it.
//
//   makeBoard(canvas, opts) -> board          opts: {world = "dappled-downs", post = true, hover = true,
//                                              onClick(hit, button), onHover(hit)}
//   board.stage                               stage.js: {scene, camera, renderer, canvas, onFrame, project, size,
//                                              view, room}
//   board.load(zoneId, world?) -> Promise<zone>  fetches the zone of that world (default: opts.world) and the kit,
//                                              builds it, opens the camera on it
//   board.setOpen(heroCells)                  [[x, y]]: a building opens while a hero stands inside it
//   board.setDoors(openCells)                 the zone's doors on these cells stand open, the others shut
//   board.setFog(fog)                         the snapshot's map.fog {seen, known} (hex, one bit a square), or null:
//                                              never-seen is dark, known is dimmed, seen is lit (diorama/fog.js)
//   board.cellAt(px, py) -> [x, y] | null     CSS pixels of the canvas
//   board.objectAt(px, py) -> {kind, cell, depth, name, ...} | null   (pick.js)
//   board.focus([x, y], ms)                   glide the camera's look point to that square (0: at once)
//   board.frameTo({x, y, dist}, ms)           glide the look point (squares, not a cell) and the distance together
//   board.seen(view) -> the view as the board draws it (tilted up out of a roof or the rock: camera.js clearOf)
//   board.far() -> the camera's farthest distance (the whole zone)
//   board.onFrame(fn) -> off
//   board.setHover(cell, colour), board.setPath(cells), board.knock(cells), board.addPick(fn) -> off
//   board.setArea(cells | null, colour)       a cone's or a cube's squares tinted on the ground (area-mark.js)
//   board.flashArea(cells, colour)            the squares a cast covered: they hold, then fade
//   board.setWatch(watch | null, centre)      what a figure watches ({facing, cone, sight, sees, sneak, walks}):
//                                              its reach and its vision cone from centre [x, y] (watch-mark.js);
//                                              null fades it
//   board.zone() -> the zone shown, board.view() -> the camera's view, board.dispose()
//   board.hover(px, py) -> {kind: "door" | "exit" | "object", name, hint, cell} | null   what is under the pointer
//                                              and what a click does (diorama/hints.js); it lights up from within
//                                              or behind. board.hover(null) clears it.

import { clearOf, frameTo, lookAt, makeRig, open, openYaw, resettle, step, zoomLimits } from "./camera.js";
import { makeControls } from "./controls.js";
import { makeCameraKeys } from "./keys.js";
import { makeDiorama } from "./diorama/index.js";
import { hintOf } from "./diorama/hints.js";
import { groundUrl, json, loadIndex } from "./diorama/kit-files.js";
import { waterBytes } from "./diorama/tiles.js";
import { makeGround } from "./ground.js";
import { makeLight } from "./light.js";
import { makeMarks } from "./marks.js";
import { makeAreas } from "./area-mark.js";
import { makeWatchMark } from "./watch-mark.js";
import { makePick } from "./pick.js";
import { makeStage } from "./stage.js";

const WORLDS = "/content/worlds/";

function makeParts(canvas, opts) {
  const stage = makeStage(canvas);
  const ground = makeGround(stage);
  stage.room = ground.room; // the light of a room, for the figures' models (diorama/room-light.js roomLit)
  const marks = makeMarks(stage);
  marks.areas = makeAreas(stage);
  marks.watch = makeWatchMark(stage);
  ground.setMarks(marks.texture);
  const light = makeLight(stage);
  const diorama = makeDiorama(stage, ground, light, { post: opts.post !== false });
  return { stage, ground, marks, light, diorama, rig: makeRig() };
}

// Every frame: the camera's glides, then each part, then the light's shadow box on the view.
function frameOf(parts, zoneNow) {
  const { stage, ground, marks, light, diorama, rig } = parts;
  return (t) => {
    const size = stage.size();
    if (size.w !== rig.size.w || size.h !== rig.size.h) {
      rig.size = size;
      resettle(rig);
    }
    step(rig, t);
    stage.aim(seenOf(diorama, rig.now)); // never from inside a roof or the rock
    ground.frame(t);
    marks.frame(t);
    marks.areas.frame(t);
    marks.watch.frame(t);
    diorama.frame(t, rig.now);
    const zone = zoneNow();
    if (zone) light.frame(rig.now, { W: zone.width, H: zone.height });
  };
}

function seenOf(diorama, view) {
  const solid = diorama.pickables();
  return clearOf(view, [...solid.buildings, ...solid.rock]);
}

async function fetchZone(world, zoneId) {
  const [index, zone] = await Promise.all([loadIndex(), json(`${WORLDS}${world}/zones/${zoneId}.json`)]);
  if (zone.id !== zoneId) throw new Error(`the zone file ${zoneId}.json says it is ${zone.id}`);
  return { index, zone };
}

// The zone stands: its marks, its water, and the camera opened on its middle.
function showZone(parts, zone) {
  const { stage, ground, marks, rig } = parts;
  marks.draw(zone);
  marks.setExits(parts.diorama.ringExits()); // a way out a set stands over glows from its shaft instead
  ground.setWater(waterBytes(zone));
  stage.resize();
  rig.size = stage.size();
  rig.map = { W: zone.width, H: zone.height };
  open(rig, zone.width / 2, zone.height / 2, openYaw(zone));
}

// The pointer over the board: the hover square, the light of a door or a card, and the page's own handler. A thing
// that lights up under the pointer (a door, a way out, a named thing) wears no square: its light is the answer, and
// a square drawn on the ground would show inside it (down the old well's shaft).
function hoverOf({ marks, diorama }, pick, opts) {
  return (px, py) => {
    const hit = px === null ? null : pick.objectAt(px, py);
    const found = hintOf(pick.zone(), hit, diorama.doorOf);
    if (opts.hover !== false) marks.setHover(found ? null : (hit?.cell ?? null));
    diorama.hover(found);
    opts.onHover?.(hit);
  };
}

// What is under the pointer and what a click does; the thing lights up (diorama.hover).
function hintAt({ diorama }, pick, px, py) {
  const hit = px === null || px === undefined ? null : pick.objectAt(px, py);
  const found = hintOf(pick.zone(), hit, diorama.doorOf);
  diorama.hover(found);
  return found;
}

function disposeBoard(parts, controls, keys) {
  controls.dispose();
  keys.dispose();
  parts.diorama.dispose();
  parts.light.dispose?.();
  parts.ground.dispose();
  parts.stage.dispose();
}

export function makeBoard(canvas, opts = {}) {
  const parts = makeParts(canvas, opts);
  const { stage, ground, marks, diorama, rig } = parts;
  const still = !!globalThis.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  const glide = (ms) => (still ? 0 : ms);
  const now = () => performance.now();
  let zone = null;
  let asked = null; // the zone id the last load() asked for
  const pick = makePick({ stage, zone: () => zone, diorama });
  stage.onFrame(frameOf(parts, () => zone));
  const onClick = (px, py, button) => opts.onClick?.(pick.objectAt(px, py), button);
  const onHover = opts.hover === false && !opts.onHover ? () => {} : hoverOf(parts, pick, opts);
  const controls = makeControls(canvas, { rig, now, glide, onClick, onHover });
  const keys = makeCameraKeys({ rig, onFrame: stage.onFrame, now }); // W A S D held move, Q E held turn

  // The scene shows nothing while a zone is built: no half-built village, no old zone under the new one.
  async function load(zoneId, world) {
    asked = zoneId;
    stage.scene.visible = false;
    const { index, zone: next } = await fetchZone(world || opts.world || "dappled-downs", zoneId);
    const url = groundUrl(index, next.id);
    const built = await Promise.all([ground.load(next, url), diorama.load(next, index)]);
    if (asked !== zoneId || built[1] === false) return null; // another zone was asked for meanwhile
    zone = Object.assign(next, { groundUrl: url }); // the minimap shows the same painting (ui/minimap.js)
    showZone(parts, zone);
    stage.scene.visible = true;
    return zone;
  }

  stage.start();
  return {
    stage,
    load,
    setOpen: (heroCells) => diorama.setOpen(heroCells),
    setDoors: (openCells) => diorama.setDoors(openCells),
    setFog: (fog) => ground.setFog(fog),
    knock: (cells) => diorama.knock(cells, now()),
    cellAt: (px, py) => pick.cellAt(px, py),
    groundCellAt: (px, py) => pick.groundCellAt(px, py),
    objectAt: (px, py) => pick.objectAt(px, py),
    addPick: (fn) => pick.add(fn),
    focus: ([x, y], ms = 0) => lookAt(rig, x + 0.5, y + 0.5, glide(ms), now()),
    frameTo: (view, ms = 0) => frameTo(rig, view, glide(ms), now()),
    seen: (view) => seenOf(diorama, view),
    far: () => zoomLimits(rig)[1],
    onFrame: (fn) => stage.onFrame(fn),
    setHover: (cell, colour) => marks.setHover(cell, colour),
    setPath: (cells) => marks.setPath(cells),
    setArea: (cells, colour) => marks.areas.setArea(cells, colour),
    flashArea: (cells, colour) => marks.areas.flashArea(cells, colour, now()),
    setWatch: (watch, centre) => marks.watch.setWatch(watch, centre),
    hover: (px, py) => hintAt(parts, pick, px, py),
    zone: () => zone,
    view: () => rig.now,
    rig,
    dispose: () => disposeBoard(parts, controls, keys),
  };
}
