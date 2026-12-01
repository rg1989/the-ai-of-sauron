// The roof of a house (ported from the old houses.js). A full rectangle may wear a gable roof (two slopes, a ridge
// cap, painted gable ends, a chimney seated on the slope); any other footprint wears a hip roof (roof.js). The walls
// stand on the middles of their squares (house-walls.js): a roof meets the top of the walls at their outer faces and
// reaches out past them by the recipe's overhang; a gable end stands on the end wall.
//
// A round building (a hip roof over walls that run slantwise) wears a pointed roof of as many sides (cone.js).
//
//   gabled(house, recipe, kit) -> the roof is a gable roof
//   coned(house, recipe) -> cone.js coneRoof | null   the pointed roof of a round building
//   hipSpec(recipe) -> {eaves, pitch, overhang, max}   the hip roof over a footprint's squares (roof.js), so that it
//                                                     stands at the walls' height over their outer faces
//   addRoof(house, recipe, kit, lambert)   sets house.roof, house.top, house.heights and house.chimney

import * as THREE from "../../../vendor/three/three.module.js";
import { INK, shadowTwin, shapeOf, solid } from "./house-parts.js";
import { coneRoof } from "./cone.js";
import { paintedLook } from "./rock-look.js";
import { eavesOf, facetTones, ridgesOf, sagged, tentPoles, toneOf, valance } from "./roof-dress.js";
import { CHIMNEY, CHIMNEY_LID, chimneySpot, hipRoof, roofHeights } from "./roof.js";
import { THICK } from "./wall-graph.js";

const ROOF_THICK = 0.12;
const THATCH_THICK = 0.24; // a thatch is thick: its eaves show it
const FASCIA_WOOD = 0x8a6448; // the fascia and the underside of a roof: dark painted wood, not black
const INSET = 0.5 - THICK / 2; // from the edge of a wall square to the wall's outer face
const PLASTER = 0xead7b0;

export function gabled(house, recipe, kit) {
  const spec = recipe.roof;
  return spec.kind === "gable" && house.building.rect && kit.has(spec.gable);
}

export function coned(house, recipe) {
  if (house.cone !== undefined) return house.cone;
  const spec = recipe.roof;
  const round = spec?.kind === "hip" && house.graph?.runs.some((run) => run.dx !== 0 && run.dy !== 0);
  const points = round
    ? [...house.graph.nodes.values()].filter((n) => !n.foreign).map((n) => [n.x + 0.5, n.y + 0.5])
    : [];
  house.cone = round
    ? coneRoof(points, {
        tall: recipe.walls.tall,
        face: THICK / 2,
        overhang: spec.overhang,
        pitch: spec.pitch,
        max: spec.max,
        tile: spec.tile,
      })
    : null;
  return house.cone;
}

// The slates of a roof of many slopes, each slope shaded by the way it faces (roof-dress.js).
function tonedSlates(made, slates) {
  const shape = shapeOf({ positions: made.positions, uvs: made.uvs });
  shape.setAttribute("color", new THREE.Float32BufferAttribute(facetTones(made.positions), 3));
  return solid(new THREE.Mesh(shape, slates));
}

function conedRoof(roof, house, made, slates, ink) {
  roof.add(tonedSlates(made, slates));
  const strip = new THREE.BufferGeometry();
  strip.setAttribute("position", new THREE.Float32BufferAttribute(made.fascia, 3));
  strip.computeVertexNormals();
  roof.add(solid(new THREE.Mesh(strip, ink)));
  roof.add(solid(ridgesOf(made.ridges, slates, house)));
  return made.top;
}

export function hipSpec(recipe) {
  const spec = recipe.roof;
  const slope = Math.tan((spec.pitch * Math.PI) / 180);
  return {
    eaves: recipe.walls.tall - INSET * slope,
    pitch: spec.pitch,
    overhang: spec.overhang - INSET,
    max: spec.max,
  };
}

function hippedRoof(roof, house, recipe, slates, ink) {
  const made = hipRoof(house.building.cells, { ...hipSpec(recipe), tile: recipe.roof.tile });
  if (recipe.roof.sag) sagged(made, house.building.box, hipSpec(recipe).eaves, recipe.roof.sag);
  roof.add(tonedSlates(made, slates));
  dressTent(roof, house, recipe, { made, slates, ink });
  const strip = new THREE.BufferGeometry();
  strip.setAttribute("position", new THREE.Float32BufferAttribute(made.fascia, 3));
  strip.computeVertexNormals();
  roof.add(solid(new THREE.Mesh(strip, ink)));
  return made.top;
}

// A tent's hip roof: a scalloped valance of its canvas round the eaves, and a flagged pole at each end of its ridge.
function dressTent(roof, house, recipe, { made, slates, ink }) {
  const spec = recipe.roof;
  if (spec.valance) {
    const hang = valance(eavesOf(made.fascia, 6), spec.valance, spec.tile);
    roof.add(solid(new THREE.Mesh(shapeOf(hang), slates)));
  }
  if (!spec.poles) return;
  const flag = new THREE.MeshLambertMaterial({ color: 0xd8453a });
  house.roofMaterials.push(flag);
  roof.add(tentPoles(house.building.box, made.top, { wood: ink, flag }));
}

// One slope of a gable roof, in a frame where the ridge runs along x and the slope comes down toward +z. A thatch
// is thick and its eaves and ends are thatch too.
function slopeOf(length, span, eaves, pitch, spec, materials) {
  const run = span / 2 + spec.overhang;
  const slant = run / Math.cos(pitch);
  const along = length + 2 * spec.overhang;
  const thatch = /thatch/.test(spec.piece);
  const thick = thatch ? THATCH_THICK : ROOF_THICK;
  const shape = new THREE.BoxGeometry(along, thick, slant);
  const uv = shape.attributes.uv;
  for (let i = 0; i < uv.count; i++) {
    const top = i >= 8 && i < 12;
    uv.setXY(i, (uv.getX(i) * along) / spec.tile, (uv.getY(i) * (top ? slant : thick)) / spec.tile);
  }
  const { ink, slope } = materials;
  const side = thatch ? slope : ink;
  const mesh = solid(new THREE.Mesh(shape, [side, side, slope, ink, side, side])); // the top wears the slates
  const rise = (span / 2) * Math.tan(pitch);
  mesh.position.set(0, eaves + rise - (run / 2) * Math.tan(pitch), run / 2); // the middle of the slope's top line
  mesh.position.addScaledVector(new THREE.Vector3(0, Math.cos(pitch), Math.sin(pitch)), -thick / 2);
  mesh.rotation.x = pitch;
  return mesh;
}

function gableShape(span, rise, eaves) {
  const shape = new THREE.BufferGeometry();
  shape.setAttribute(
    "position",
    new THREE.Float32BufferAttribute([-span / 2, 0, 0, span / 2, 0, 0, 0, rise, 0], 3),
  );
  shape.setAttribute("uv", new THREE.Float32BufferAttribute([0, 0, 1, 0, 0.5, 1], 2));
  shape.setAttribute("normal", new THREE.Float32BufferAttribute([0, 0, 1, 0, 0, 1, 0, 0, 1], 3));
  shape.translate(0, eaves, 0);
  return shape;
}

// A slope's own slates, as light as the way it faces makes it (roof-dress.js toneOf).
function slopeMaterial({ slates, lambert, house }, spec, size, turn) {
  const face = Math.sign(Math.cos(turn)); // +1: the slope comes down toward +z in the frame
  const [nx, nz] = size.alongZ ? [face * Math.sin(size.pitch), 0] : [0, face * Math.sin(size.pitch)];
  const k = toneOf([nx, Math.cos(size.pitch), nz]);
  const slope = lambert({
    map: slates.map,
    color: new THREE.Color(spec.tint || "#ffffff").multiplyScalar(k),
  });
  if (/thatch/.test(spec.piece))
    paintedLook(slope, "vFogAt", { edge: size.eaves, broad: 0.3 }); // no straw carpet
  else if (/canvas/.test(spec.piece)) paintedLook(slope, "vFogAt", { broad: 0.3 }); // nor a pattern of tiles
  house.roofMaterials.push(slope);
  return slope;
}

// The ridge: a thatch's thick rounded roll of straw, else a cap of dark wood.
function ridgeOf(size, spec, materials) {
  const long = size.length + 2 * spec.overhang + 0.04;
  const top = size.eaves + size.rise;
  if (/thatch/.test(spec.piece)) {
    const roll = new THREE.CylinderGeometry(0.2, 0.2, long, 14).rotateZ(Math.PI / 2);
    const uv = roll.attributes.uv;
    for (
      let i = 0;
      i < uv.count;
      i++ // the straw runs round the roll, as it is laid over a ridge
    )
      uv.setXY(i, (uv.getY(i) * long) / spec.tile, (uv.getX(i) * 1.26) / spec.tile);
    const mesh = solid(new THREE.Mesh(roll, materials.slates));
    mesh.position.y = top - 0.02;
    return mesh;
  }
  const cap = solid(new THREE.Mesh(new THREE.BoxGeometry(long, 0.08, 0.2), materials.ink));
  cap.position.y = top + 0.02;
  cap.rotation.x = Math.PI / 4;
  return cap;
}

// The gable ends: a plain plaster triangle, and the painted gable just before it; the roof's "gableTint" multiplies
// both (this house's own materials).
function addGableEnds(frame, house, size, kit, spec, lambert) {
  const tint = new THREE.Color(spec.gableTint || "#ffffff");
  const plaster = lambert({ color: new THREE.Color(PLASTER).multiply(tint) });
  const painted = lambert({ map: kit.texture(spec.gable), alphaTest: 0.5, color: tint });
  house.roofMaterials.push(plaster, painted);
  for (const turn of [Math.PI / 2, -Math.PI / 2]) {
    const holder = new THREE.Group();
    holder.rotation.y = turn;
    const back = solid(new THREE.Mesh(gableShape(size.span, size.rise, size.eaves), plaster));
    back.position.z = size.length / 2 - 0.02;
    const front = solid(new THREE.Mesh(gableShape(size.span, size.rise, size.eaves), painted));
    front.position.z = size.length / 2;
    holder.add(back, front);
    frame.add(holder);
  }
}

// The box of the walls' outer faces.
function facesBox(house) {
  const { x0, y0, x1, y1 } = house.building.box;
  return { x0: x0 + INSET, y0: y0 + INSET, x1: x1 - INSET, y1: y1 - INSET };
}

function gableSize(house, recipe) {
  const { x0, y0, x1, y1 } = facesBox(house);
  const alongZ = y1 - y0 > x1 - x0; // the ridge runs along the longer side
  const span = alongZ ? x1 - x0 : y1 - y0;
  const pitch = (recipe.roof.pitch * Math.PI) / 180;
  const length = alongZ ? y1 - y0 : x1 - x0;
  return { alongZ, span, length, pitch, eaves: recipe.walls.tall, rise: (span / 2) * Math.tan(pitch) };
}

function gableRoof(roof, house, recipe, kit, materials) {
  const spec = recipe.roof;
  const size = gableSize(house, recipe);
  const { x0, y0, x1, y1 } = facesBox(house);
  roof.position.set((x0 + x1) / 2, 0, (y0 + y1) / 2);
  const frame = new THREE.Group(); // built with the ridge along x, then turned
  frame.rotation.y = size.alongZ ? Math.PI / 2 : 0;
  roof.add(frame);
  for (const turn of [0, Math.PI]) {
    const holder = new THREE.Group();
    holder.rotation.y = turn;
    const slope = slopeMaterial(materials, spec, size, turn);
    holder.add(slopeOf(size.length, size.span, size.eaves, size.pitch, spec, { ...materials, slope }));
    frame.add(holder);
  }
  frame.add(ridgeOf(size, spec, materials));
  addGableEnds(frame, house, size, kit, spec, materials.lambert);
  if (recipe.chimney) addChimney(roof, house, recipe, kit, materials);
  return size.eaves + size.rise + 0.5;
}

// The chimney stands in the roof's own frame (not the turned one), where chimneySpot says, so a click finds it: a
// brick stack, a brick lid a little wider, and the dark mouth of the flue in it.
function addChimney(roof, house, recipe, kit, { lambert }) {
  const spot = chimneySpot(facesBox(house), recipe.walls.tall, recipe.roof.pitch);
  const stackTop = spot.top - CHIMNEY_LID;
  const brick = lambert({ map: kit.bricks });
  const lidBrick = lambert({ map: kit.bricks, color: 0xb59a8c });
  house.roofMaterials.push(brick, lidBrick);
  const high = stackTop - spot.bottom;
  const shape = new THREE.BoxGeometry(CHIMNEY, high, CHIMNEY);
  const uv = shape.attributes.uv;
  for (let i = 0; i < uv.count; i++) if (i < 8 || i >= 16) uv.setY(i, (uv.getY(i) * high) / CHIMNEY); // bricks keep their shape
  const stack = solid(new THREE.Mesh(shape, brick));
  stack.position.set(spot.x - roof.position.x, (stackTop + spot.bottom) / 2, spot.z - roof.position.z);
  const lid = solid(
    new THREE.Mesh(new THREE.BoxGeometry(spot.half * 2, CHIMNEY_LID, spot.half * 2), lidBrick),
  );
  lid.position.set(stack.position.x, stackTop + CHIMNEY_LID / 2, stack.position.z);
  const soot = lambert({ color: INK });
  house.roofMaterials.push(soot);
  const flue = new THREE.Mesh(
    new THREE.PlaneGeometry(CHIMNEY * 0.55, CHIMNEY * 0.55).rotateX(-Math.PI / 2),
    soot,
  );
  flue.position.set(stack.position.x, spot.top + 0.004, stack.position.z);
  roof.add(stack, lid, flue);
  house.chimney = spot;
}

export function addRoof(house, recipe, kit, lambert) {
  const spec = recipe.roof;
  const roof = new THREE.Group();
  const slates = lambert({
    map: kit.texture(spec.piece),
    color: spec.tint || "#ffffff",
    side: THREE.DoubleSide,
  });
  const toned = lambert({
    map: slates.map,
    color: spec.tint || "#ffffff",
    side: THREE.DoubleSide,
    vertexColors: true,
  });
  if (/thatch/.test(spec.piece))
    paintedLook(toned, "vFogAt", { edge: recipe.walls.tall, broad: 0.3 }); // no carpet
  else if (/canvas/.test(spec.piece)) paintedLook(toned, "vFogAt", { broad: 0.3 }); // of straw, no tile pattern
  const wood = kit.has("wall-plank") ? kit.texture("wall-plank") : null;
  const ink = lambert({ map: wood, color: FASCIA_WOOD, side: THREE.DoubleSide });
  house.roofMaterials.push(slates, toned, ink);
  const materials = { slates, ink, lambert, house };
  const cone = coned(house, recipe);
  if (cone) house.top = conedRoof(roof, house, cone, toned, ink);
  else if (gabled(house, recipe, kit)) house.top = gableRoof(roof, house, recipe, kit, materials);
  else house.top = hippedRoof(roof, house, recipe, toned, ink);
  house.roof = roof;
  house.group.add(shadowTwin(roof)); // the room keeps the roof's shade while the roof is up
  house.heights = cone
    ? new Map(house.building.cells.map(([x, y]) => [`${x},${y}`, cone.heightAt(x + 0.5, y + 0.5)]))
    : roofHeights(house.building.cells, hipSpec(recipe));
  house.group.add(roof);
}
