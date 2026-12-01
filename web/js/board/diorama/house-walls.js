// The walls of a house: one rule for every wall of every building, yard and room (wall-graph.js, slab-shape.js). A
// wall is a slab THICK across on the line of its wall squares, its painting on both faces and its ends, a cap on
// top, a post where runs meet; a door or a window is a hole through it. Each run is a mesh of its own: while the
// building is open the runs between the camera and the room sink (house-motion.js), and a post sinks only with all
// the runs it joins. The doors stand in their holes (house-doors.js); a window is its painting on the outer face
// with the glass cut out, and the glass a pane set back in the hole, lit from inside at night.
//
//   addWalls(house, graph, recipe, kit, look)   look: {lambert(options, indoors), tall, period, outside, inside, cap}
//     sets house.walls: [{body, mesh, notched, twin, doors, out: [x, z], inner, x, z, sunk}], house.posts: [{mesh,
//     walls, sunk}]; notched: the run with its doorways cut to the top, shown instead of mesh while it is sunk, or
//     null; twin: its shadow
//   cutWall(wall, secret)   secret: a flag for each of wall.doors, true while it is hidden and shut: its doorway is
//                           not cut, standing or sunk, nor in the shadow (house-motion.js)
//   holeOfWindow(piece, id, middle, tall, at?) -> hole   the glass of a window painting as a hole (slab-shape.js);
//                                         at: the height of its middle, if the recipe says (walls.windowAt)

import * as THREE from "../../../vendor/three/three.module.js";
import { ORDER } from "../order.js";
import { addDoor, doorHole } from "./house-doors.js";
import { shadowTwin, shapeOf, solid } from "./house-parts.js";
import { coned, gabled, hipSpec } from "./house-roof.js";
import { roofHeights } from "./roof.js";
import { pierShape, postShape, slabShape } from "./slab-shape.js";
import { THICK } from "./wall-graph.js";

const UNDER_ROOF = 0.03; // a wall under a hip roof that dips stops this much under it
// The glass of each window painting, [left, top, right, bottom] as parts of the painting, and the shape of its hole.
const GLASS = {
  "window-shutter": { box: [0.31, 0.11, 0.69, 0.67], head: "flat" },
  "window-small": { box: [0.32, 0.14, 0.68, 0.79], head: "flat" },
  "window-round": { box: [0.17, 0.17, 0.83, 0.83], head: "round" },
  "window-arched": { box: [0.22, 0.1, 0.78, 0.88], head: "arch" },
  "window-shop": { box: [0.1, 0.32, 0.9, 0.9], head: "flat" },
};
const PLAIN = { box: [0.25, 0.15, 0.75, 0.8], head: "flat" };
const key = (x, y) => `${x},${y}`;

// How high a wall stands on a square: the walls' height, and under a hip roof that dips a hair under the roof over
// the faces of a wall through the middle of the square.
function riseOf(house, recipe, kit, tall) {
  if (!recipe.roof || gabled(house, recipe, kit)) return () => tall;
  const cone = coned(house, recipe);
  if (cone) return (x, y) => Math.min(tall, cone.heightAt(x + 0.5, y + 0.5) - UNDER_ROOF);
  const spec = hipSpec(recipe);
  const heights = roofHeights(house.building.cells, spec);
  const drop = (THICK / 2) * Math.tan((spec.pitch * Math.PI) / 180) + UNDER_ROOF;
  return (x, y) => Math.min(tall, (heights.get(key(x, y)) ?? Infinity) - drop);
}

export function holeOfWindow(piece, id, middle, tall, at = null) {
  const glass = GLASS[id] || PLAIN;
  const wide = Math.min(piece.wide || 1.1, 1.1);
  const high = (wide * piece.px[1]) / piece.px[0];
  const centre = at ?? Math.min(0.9, tall * 0.56); // a tower's recipe may set its windows up it (walls.windowAt)
  const [l, t, r, b] = glass.box;
  return {
    at: middle + ((l + r) / 2 - 0.5) * wide,
    wide: (r - l) * wide,
    bottom: centre + (0.5 - b) * high,
    top: centre + (0.5 - t) * high,
    head: glass.head,
    painting: { wide, high, centre, middle, box: glass.box },
  };
}

// The window painting with its glass cut out (a canvas), once for each painting.
const framesOf = new WeakMap();
function frameOnly(texture, box) {
  if (framesOf.has(texture)) return framesOf.get(texture);
  const image = texture.image;
  if (!image?.width || typeof document === "undefined") return texture;
  const canvas = document.createElement("canvas");
  canvas.width = image.width;
  canvas.height = image.height;
  const pen = canvas.getContext("2d");
  if (!pen?.drawImage) return texture;
  pen.drawImage(image, 0, 0);
  const [l, t, r, b] = box;
  pen.clearRect(l * image.width, t * image.height, (r - l) * image.width, (b - t) * image.height);
  const frame = new THREE.CanvasTexture(canvas);
  frame.colorSpace = texture.colorSpace;
  frame.anisotropy = texture.anisotropy;
  framesOf.set(texture, frame);
  return frame;
}

function windowMaterials(house, recipe, kit, look) {
  if (!house.windowMaterial) {
    const map = kit.texture(recipe.window);
    const glass = GLASS[recipe.window] || PLAIN;
    house.windowMaterial = look.lambert({ map, side: THREE.DoubleSide }); // the pane: lit from inside at night
    house.windowMaterial.emissiveMap = map;
    house.frameMaterial = look.lambert({
      map: frameOnly(map, glass.box),
      alphaTest: 0.5,
      color: recipe.windowTint || 0xffffff,
    }); // its shutters too
  }
  return { pane: house.windowMaterial, frame: house.frameMaterial };
}

// The window's painting on the outer face (its glass cut out) and the pane, set just behind it, so from the room the
// window is a hole with its reveal and the glass at the far end of it, flush with the outer painting.
function addWindow(body, frame, hole, out, materials) {
  const { wide, high, centre, middle, box } = hole.painting;
  const decal = new THREE.Mesh(new THREE.PlaneGeometry(wide, high), materials.frame);
  const pane = new THREE.PlaneGeometry(hole.wide, hole.top - hole.bottom);
  const uv = pane.attributes.uv;
  const [l, t, r, b] = box;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, l + uv.getX(i) * (r - l), 1 - b + uv.getY(i) * (b - t));
  const glass = new THREE.Mesh(pane, materials.pane);
  const along = frame.along;
  const place = (mesh, s, y, h) => {
    mesh.position.set(frame.x + along[0] * s + out[0] * h, y, frame.z + along[1] * s + out[1] * h);
    mesh.rotation.y = Math.atan2(out[0], out[1]);
    mesh.renderOrder = ORDER.scenery;
    mesh.receiveShadow = true;
    body.add(mesh);
  };
  place(decal, middle, centre, THICK / 2 + 0.006);
  place(glass, hole.at, (hole.top + hole.bottom) / 2, THICK / 2 - 0.035); // near the outer face: a deep reveal inside
  return [decal, glass];
}

// The hand of a run that looks out of the building, as a step [x, z]: the side that is no room, or away from the
// building's middle when both are (a yard wall) or neither is (a partition: it sinks whenever the building opens).
function outOf(run, house, middle) {
  const left = [run.dy / run.step, -run.dx / run.step];
  if (run.inside.left !== run.inside.right) return run.inside.left ? [-left[0], -left[1]] : left;
  const toMiddle = (house.middle[0] - middle[0]) * left[0] + (house.middle[1] - middle[1]) * left[1];
  return toMiddle > 0 ? [-left[0], -left[1]] : left;
}

function runFrame(run) {
  const [x0, y0] = run.cells[0];
  return { x: x0 + 0.5, z: y0 + 0.5, along: [run.dx / run.step, run.dy / run.step] };
}

function holesOf(run, recipe, kit, look) {
  const holes = [];
  const doors = [];
  for (const opening of run.openings || []) {
    if (opening.kind === "window" && recipe.window) {
      holes.push({
        ...holeOfWindow(
          kit.piece(recipe.window),
          recipe.window,
          opening.at,
          look.tall,
          recipe.walls.windowAt,
        ),
        opening,
      });
    }
    if (opening.kind === "door" && recipe.door) {
      const hole = doorHole(opening, run, recipe, kit, look);
      holes.push(hole);
      doors.push({ opening, hole });
    }
  }
  return { holes, doors };
}

// The run's shapes while the doors marked in `secret` (one flag a door, in order) are hidden: standing, with the
// holes of the other doors and its windows; sunk, the other doors' holes cut up to the top (slab-cap.js), so the
// stub leaves their doorways open where the whole run would lay a strip of the wall over the door across it. A
// hidden door's doorway is not cut at all: nothing gives it away, not even a hole of light in the wall's shadow.
function cutOf(run, spec, doors, secret) {
  const kept = new Set(doors.filter((_, i) => !secret[i]).map((door) => door.hole));
  const gone = new Set(doors.filter((_, i) => secret[i]).map((door) => door.hole));
  const openings = spec.openings.filter((hole) => !gone.has(hole));
  const notch = (hole) => (kept.has(hole) ? { ...hole, top: spec.tall, head: "flat" } : hole);
  return {
    standing: shapeOf(slabShape(run, { ...spec, openings })),
    sunk: doors.length ? shapeOf(slabShape(run, { ...spec, openings: openings.map(notch) })) : null,
  };
}

// The wall cut as its doors are hidden now: each set of hidden doors is cut once, when the board first says so,
// and kept (never on a hover or as the wall sinks). The standing run, its sunk stub and its shadow change together.
export function cutWall(wall, secret) {
  const key = secret.map(Number).join("");
  if (key === wall.cutKey) return;
  wall.cutKey = key;
  if (!wall.cuts.has(key)) wall.cuts.set(key, wall.cutFor(secret));
  const { standing, sunk } = wall.cuts.get(key);
  wall.mesh.geometry = standing;
  if (wall.notched) wall.notched.geometry = sunk;
  if (wall.twin) wall.twin.geometry = standing;
}

function addRun(house, run, recipe, kit, look) {
  const rise = riseOf(house, recipe, kit, look.tall);
  const tall = Math.min(...run.cells.map(([x, y]) => rise(x, y)));
  const frame = runFrame(run);
  const mid = [frame.x + (frame.along[0] * run.length) / 2, frame.z + (frame.along[1] * run.length) / 2];
  const out = outOf(run, house, mid);
  const { holes, doors } = holesOf(run, recipe, kit, look);
  const spec = { thick: THICK, tall, period: look.period, paint: look.paint, openings: holes };
  const materials = [look.outside, look.inside, look.cap, look.reveal];
  const cutFor = (secret) => cutOf(run, spec, doors, secret);
  const open = doors.map(() => false); // no door hidden: the board has not told yet
  const first = cutFor(open);
  const mesh = solid(new THREE.Mesh(first.standing, materials));
  const body = new THREE.Group(); // what sinks when the camera looks into the room
  body.add(mesh);
  const notched = doors.length ? solid(new THREE.Mesh(first.sunk, materials)) : null;
  if (notched) body.add(notched);
  if (notched) notched.visible = false;
  const windows = holes.filter((hole) => hole.painting);
  const panes = []; // a sunk wall hides its windows (house-motion.js): no awning lying flat on a stub
  if (windows.length) {
    const materials = windowMaterials(house, recipe, kit, look);
    for (const hole of windows) panes.push(...addWindow(body, frame, hole, out, materials));
  }
  house.group.add(body);
  const before = house.doors.length;
  for (const { opening, hole } of doors)
    addDoor(house, { frame, out, hole, opening, tall }, recipe, kit, look);
  const inner = run.inside.left && run.inside.right;
  for (const door of house.doors.slice(before)) door.inner = inner;
  const wall = {
    body,
    mesh,
    panes,
    doors: house.doors.slice(before),
    notched, // the run as it stands sunk: its doorways open to the top (house-motion.js)
    cutFor, // (secret) -> {standing, sunk}: its shapes while those doors are hidden (cutWall)
    cuts: new Map([[open.map(Number).join(""), first]]),
    cutKey: open.map(Number).join(""),
    out,
    inner,
    x: mid[0],
    z: mid[1],
    sunk: 0,
  };
  house.walls.push(wall);
  return { wall, spec };
}

function addPost(house, shape, walls, look, pier = false) {
  const mesh = solid(new THREE.Mesh(shapeOf(shape), [look.outside, look.inside, look.cap, look.reveal]));
  house.group.add(mesh);
  house.posts.push({ mesh, walls, sunk: 0, pier });
}

// The runs that meet at each wall square.
function wallsAt(graph, walls) {
  const at = new Map();
  graph.runs.forEach((run, i) => {
    for (const [x, y] of [run.cells[0], run.cells[run.cells.length - 1]]) {
      if (!at.has(key(x, y))) at.set(key(x, y), []);
      at.get(key(x, y)).push(walls[i]);
    }
  });
  return at;
}

export function addWalls(house, graph, recipe, kit, look) {
  const rise = riseOf(house, recipe, kit, look.tall);
  const rooms = house.building.rooms;
  const inside = (x, z) => rooms.has(key(Math.floor(x), Math.floor(z)));
  const made = graph.runs.map((run) => addRun(house, run, recipe, kit, look));
  const walls = made.map((one) => one.wall);
  const meeting = wallsAt(graph, walls);
  const base = { thick: THICK, period: look.period, paint: look.paint, inside };
  for (const node of graph.nodes.values()) {
    if (!node.post) continue;
    const spec = { ...base, tall: rise(node.x, node.y) };
    addPost(house, postShape(node, spec), meeting.get(key(node.x, node.y)) || [], look);
  }
  for (const [x, y] of graph.piers) {
    const block = new Set([key(x, y), key(x + 1, y), key(x, y + 1), key(x + 1, y + 1)]);
    const within = (run) => run.cells.every(([cx, cy]) => block.has(key(cx, cy)));
    const touches = (run) => run.cells.some(([cx, cy]) => block.has(key(cx, cy)));
    // The pier is part of the wall line it stands in (the runs that go on out of it): that line, the pier, the short
    // runs inside it (and a hearth set against them) stand or sink together, as one piece (house-motion.js).
    const line = graph.runs.flatMap((run, i) => (touches(run) && !within(run) ? [walls[i]] : []));
    graph.runs.forEach((run, i) => {
      if (touches(run)) walls[i].pier = line;
    });
    addPost(house, pierShape([x, y], { ...base, tall: rise(x, y) }), line, look, true);
  }
  addTwin(house);
}

// The shadow twins of the walls, in one group: they do not sink, so the room keeps its shade while the building is
// open. A wall's twin takes its shape as its doors are hidden (cutWall).
function addTwin(house) {
  const parts = new THREE.Group();
  for (const wall of house.walls) {
    wall.twin = shadowTwin(wall.mesh);
    parts.add(wall.twin);
  }
  for (const post of house.posts) parts.add(shadowTwin(post.mesh));
  if (parts.children.length) house.group.add(parts);
}
