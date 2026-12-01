// The 3D form of each kit piece that is not a plant (solids.js): what stands, as a model of the kit's CC0 packs or as
// a kit set, where a zone or the trim of a house puts that piece. SPEC section 8: the board's painted cards are
// plants only. A form is a choice as in a zone's tiles3d (tile-models.js):
//   model  a path under art/kit/models/   or   set: a kit set (content/kit/sets/<id>.json)
//   scale  its size against the model or set; a card drawn 10% taller makes it 10% bigger
//   squash [x, y, z] stretches a model (a low fence made taller)
//   shift  [x, z] squares it is moved in its own frame before it is turned (a fence the pack draws at the edge of
//          its square stands in the middle of it)
//   face   on a square of its own it stands in the middle of it, turned square to the lane: "line" lies along
//          its row or column of like squares (a fence, a gate), else as "open"; "open" faces the open squares
//          beside it (a trough, a haystack). With no face it is turned at random (rubble, a crystal).
//   turn   degrees added to the way it faces (a cart that stands along its wall, not into the street)
//   out    squares its middle stands out from the wall it is leant on (trim.js), so its back touches the wall
//   tint   a colour the model wears (a churn's dull metal in place of the pack's pale blue)
//   plant  {piece, up, tall}: a plant card on top of it, `up` squares above its foot (the flowers of a planter);
//          the piece is a plant of the kit
// The scales were set by eye on the dev page (recordings/board/fix-*.png).
//
//   FORMS: {piece id: form}

const NATURE = "kenney-nature-kit/";
const GRAVEYARD = "kenney-graveyard-kit/";
const VILLAGE = "quaternius-lowpoly-village/";
const FENCE = { scale: 0.8, squash: [1, 1.6, 1], shift: [0, 0.47], face: "line" };

export const FORMS = {
  // on a square of their own (a zone's "at")
  "fence-rope": { ...FENCE, model: `${NATURE}fence_simple.glb` },
  "fence-picket": { ...FENCE, model: `${NATURE}fence_planks.glb`, squash: [1, 1.4, 1], shift: [0, 0.48] },
  "gate-garden": { ...FENCE, model: `${NATURE}fence_gate.glb` },
  "trough-water": { model: "props/FarmCrate_Empty.gltf", scale: 1.1, face: "open" },
  "birdbath-stone": { model: `${GRAVEYARD}urn-round.glb`, scale: 1.8, face: "open" },
  "haystack": { model: `${VILLAGE}Hay.glb`, scale: 4.5, face: "open" },
  // the trim of a house: under a window, leant on a wall, beside a door
  "planter-box": {
    model: "props/FarmCrate_Empty.gltf",
    scale: 0.9,
    out: 0.1,
    plant: { piece: "bush-rose", up: 0.18, tall: 0.36 },
  },
  "planter-herbs": {
    model: "props/FarmCrate_Empty.gltf",
    scale: 0.9,
    out: 0.1,
    plant: { piece: "bush-heather", up: 0.18, tall: 0.32 },
  },
  "pots-flower": {
    model: `${NATURE}pot_small.glb`,
    scale: 1.1,
    out: 0.15,
    plant: { piece: "flowers-wild", up: 0.3, tall: 0.3 },
  },
  "churns-milk": { model: "props/Bucket_Metal.gltf", scale: 0.55, out: 0.12, tint: "#8f979b" }, // knee-high, metal
  "woodpile-logs": { set: "woodpile", scale: 1.2, turn: 90, out: 0.25 }, // its bark painted, not flat peach
  "cart-hand": { model: `${VILLAGE}Cart.glb`, scale: 1, turn: 90, out: 0.2 },
  "ladder-wood": { set: "ladder", scale: 0.4, out: 0.1 }, // its top under an eave: nothing pierces a roof
  "ladder-lean": { set: "ladder", scale: 0.38, out: 0.1 },
  "sign-loaf": { set: "sign-loaf-hanging", scale: 1 }, // the painted loaf on its bracket, on a post
  // the Underburrow's rubble, crystals and stalagmites
  "rubble-stones": { model: `${GRAVEYARD}rocks.glb`, scale: 0.8, tint: "#8c7e72" }, // cave rock, not pale grey
  "rubble-timber": { set: "rubble-timber", scale: 1.6 }, // old dark timber with its grain, not orange plastic
  "crystal-shard": { set: "crystal-blue", scale: 0.35 },
  "crystal-amber": { set: "crystal-amber", scale: 0.6 },
  "crystal-pink": { set: "crystal-pink", scale: 0.6 },
  "crystal-teal": { set: "crystal-teal", scale: 0.6 },
  "crystal-violet": { set: "crystal-violet", scale: 0.6 },
  "stalagmite-small": { set: "stalagmite", scale: 0.3 },
};
