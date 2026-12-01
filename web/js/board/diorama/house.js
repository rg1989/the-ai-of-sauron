// One building of a diorama as meshes (ported from the old houses.js makeHouse): its walls (thick slabs on the
// line of its wall squares, house-walls.js), its doors, its roof, and the spill of light before its open fronts. A
// recipe with no walls builds nothing: a set piece stands for the whole building (a toll gate).
//
//   makeHouse(building, recipe, kit, room, graph) -> house
//     kit: {texture(id), px(id), piece(id), has(id), bricks, bright}; room: the ground's room light uniforms
//     (ground.js); graph: the building's walls (wall-plan.js wallPlans)
//   chimneyBox(spot) -> {x0, x1, z0, z1, top, cell}   a pointer box round a chimney

import * as THREE from "../../../vendor/three/three.module.js";
import { makeFront } from "./doorglow.js";
import { addRoof } from "./house-roof.js";
import { addWalls } from "./house-walls.js";
import { openSides } from "./open.js";
import { foggedMaterial } from "./fog.js";
import { roomLit } from "./room-light.js";

const INSIDE = 0xd8d2c8; // the inner face of a wall is a little duller
const CAP = 0xc9c0b8; // the top of a wall, when the recipe names no colour for it
const REVEAL = 0x8a6448; // a reveal when the recipe names no colour of its timber (as roof-dress FASCIA_WOOD)

function emptyHouse(building, recipe) {
  const tall = recipe.walls?.tall ?? 0;
  return {
    id: building.id,
    building,
    group: new THREE.Group(),
    materials: [],
    tall,
    walls: [],
    posts: [],
    doors: [],
    fronts: [], // the pools of light before its open fronts: [{pool, cells}]
    roof: null,
    heights: new Map(), // "x,y" -> how high the roof is over that square
    roofMaterials: [],
    windowMaterial: null,
    doorMaterial: null,
    top: tall,
    chimney: null,
    middle: [(building.box.x0 + building.box.x1) / 2, (building.box.y0 + building.box.y1) / 2],
    open: false,
    lift: 0,
  };
}

// The materials of a house: a face turned into the room takes the room's own light (indoors.js); the street side
// does not. A zone's "bright" makes them lighter, as it does its set pieces (a cave lit by torches).
function lambertOf(house, room, bright, taper) {
  return (options, indoors = false) => {
    const material = new THREE.MeshLambertMaterial(options);
    material.color.multiplyScalar(bright);
    if (indoors) roomLit(material, room);
    else foggedMaterial(material, room); // the street side is dark too where never seen
    if (taper) tapered(material, taper, house);
    house.materials.push(material);
    return material;
  };
}

// A tower that narrows as it rises (a windmill: the recipe's walls.taper, the part of its width it loses at the top
// of its walls): every part of the house, its doors, windows and roof too, drawn in towards its middle by its
// height. The walk squares and the pointer boxes stay as they are.
function tapered(material, taper, house) {
  material.userData.tapered = true;
  const before = material.onBeforeCompile;
  const key = material.customProgramCacheKey?.call(material) ?? "";
  material.onBeforeCompile = (shader, renderer) => {
    before?.call(material, shader, renderer);
    shader.uniforms.taper = { value: taper };
    shader.uniforms.taperTall = { value: house.tall };
    shader.uniforms.taperMiddle = { value: new THREE.Vector2(...house.middle) };
    shader.vertexShader =
      `uniform float taper;\nuniform float taperTall;\nuniform vec2 taperMiddle;\n${shader.vertexShader}`.replace(
        "#include <project_vertex>",
        `vec4 taperAt = modelMatrix * vec4(transformed, 1.0);
      taperAt.xz = taperMiddle + (taperAt.xz - taperMiddle) * (1.0 - taper * clamp(taperAt.y / taperTall, 0.0, 1.6));
      transformed = (inverse(modelMatrix) * taperAt).xyz;
      #include <project_vertex>`,
      );
  };
  material.customProgramCacheKey = () => `${key}|taper${taper}`;
}

// An open front lets the party in as a door does, so it glows as one that stands open.
function addFronts(house) {
  for (const run of openSides(house.building)) {
    const front = makeFront(run);
    const pool = front.children[0];
    house.materials.push(pool.material);
    house.group.add(front);
    const [ax, ay] = run.side === "north" || run.side === "south" ? [1, 0] : [0, 1];
    const cells = Array.from({ length: run.length }, (_, i) => [run.x + ax * i, run.y + ay * i]);
    house.fronts.push({ pool, cells });
  }
}

// What the walls of a house wear: their painting outside and in, the cap on top, the reveal of their holes.
function lookOf(house, recipe, kit, lambert) {
  const [wallW, wallH] = kit.px(recipe.walls.piece);
  const painting = kit.texture(recipe.walls.piece);
  return {
    lambert,
    tall: house.tall,
    paint: recipe.walls.paintTall || house.tall, // squares of wall height one wall painting covers
    period: ((recipe.walls.paintTall || house.tall) * wallW) / wallH, // and across
    outside: lambert({ map: painting, color: recipe.walls.tint || 0xffffff }), // a tint warms a cold painting
    inside: lambert(
      {
        map: kit.texture(recipe.walls.inside || recipe.walls.piece),
        color: new THREE.Color(INSIDE).multiply(new THREE.Color(recipe.walls.tint || 0xffffff)),
      },
      true,
    ),
    cap: lambert({ map: painting, color: recipe.cap || CAP }),
    // the reveal of a window or a door: dark timber lining the hole, as the posts of a timbered wall are
    reveal: lambert({
      map: kit.has("wall-plank") ? kit.texture("wall-plank") : null,
      color: recipe.posts || REVEAL,
    }),
  };
}

export function makeHouse(building, recipe, kit, room, graph) {
  const house = emptyHouse(building, recipe);
  if (!recipe.walls || !graph) return house;
  house.graph = graph;
  const lambert = lambertOf(house, room, kit.bright || 1, recipe.walls.taper || 0);
  const look = lookOf(house, recipe, kit, lambert);
  addWalls(house, graph, recipe, kit, look);
  addFronts(house);
  if (recipe.roof) addRoof(house, recipe, kit, lambert);
  const taper = recipe.walls.taper || 0;
  if (taper) for (const one of house.materials) if (!one.userData.tapered) tapered(one, taper, house); // the door light
  return house;
}

export function chimneyBox(spot) {
  return {
    x0: spot.x - spot.half,
    x1: spot.x + spot.half,
    z0: spot.z - spot.half,
    z1: spot.z + spot.half,
    top: spot.top,
    cell: spot.cell,
  };
}
