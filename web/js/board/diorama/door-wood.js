// The materials of one door that take its light under the pointer (door-hover.js lightDoor): its own, made with the
// door at load, so pointing at one door lights no other and nothing is compiled on a hover.
//
//   doorWoods(look, kit, painting) -> {room, wood, sill, gain}
//     room: the face of its leaf that looks into the room: its painting, which also carries the light (the light lies
//       on the planks, never a flat colour over them); the face looking out keeps the house's shared painting, where
//       the cracks and the spill show the door's light
//     wood: its frame, the edges of its leaves and the stub of its frame on a sunk wall: dark plain wood
//     sill: the worn timber of its threshold (wall-plank where the kit has it), drawn while its wall is sunk
//     gain: how much more light its leaf takes than the round tower door's (leafGain of its painting)
//   look: house.js lookOf (lambert(options, indoors)); painting: the leaf's painting (a crop of it: paint.js cropped)
//   leafGain(luminances) -> gain   from the linear luminances of a leaf painting's pixels: a dark leaf takes more, so
//     the light shows on every door as plainly; by the middle of them, so a white painted frame round a dark leaf
//     does not count it as pale

import * as THREE from "../../../vendor/three/three.module.js";

const WOOD = 0x3a2416;
const SILL = 0xe8cfb0; // the threshold's oak, worn lighter by feet than the plank painting
const MEASURE = 0.134; // the middle luminance of the round tower door's planks: gain 1
const GAIN = { least: 0.6, most: 2.5 };
const SAMPLE = 24; // pixels across a painting is read at

export function leafGain(luminances) {
  if (!luminances.length) return 1;
  const sorted = [...luminances].sort((a, b) => a - b);
  const middle = sorted[Math.floor(sorted.length / 2)];
  return Math.min(GAIN.most, Math.max(GAIN.least, MEASURE / Math.max(middle, 1e-3)));
}

const linear = (byte) => ((byte / 255 + 0.055) / 1.055) ** 2.4;

// The linear luminances of the painted pixels of a texture's crop, read through a small canvas; none where there is
// no picture to read (tests, a painting not loaded).
function luminancesOf(texture) {
  const image = texture?.image;
  const pen = image?.width ? globalThis.document?.createElement("canvas").getContext("2d") : null;
  if (!pen?.drawImage || !pen.getImageData) return [];
  pen.canvas.width = SAMPLE;
  pen.canvas.height = SAMPLE;
  const { offset, repeat } = texture;
  const [w, h] = [image.width, image.height];
  const top = (1 - offset.y - repeat.y) * h; // a texture's v runs up
  pen.drawImage(image, offset.x * w, top, repeat.x * w, repeat.y * h, 0, 0, SAMPLE, SAMPLE);
  const data = pen.getImageData(0, 0, SAMPLE, SAMPLE).data;
  const found = [];
  for (let i = 0; i < data.length; i += 4) {
    if (data[i + 3] < 128) continue; // round the leaf's head: not painted
    found.push(0.2126 * linear(data[i]) + 0.7152 * linear(data[i + 1]) + 0.0722 * linear(data[i + 2]));
  }
  return found;
}

const gains = new Map(); // by the painting's texture: each is read once

function gainOf(painting) {
  if (!gains.has(painting.uuid)) gains.set(painting.uuid, leafGain(luminancesOf(painting)));
  return gains.get(painting.uuid);
}

export function doorWoods(look, kit, painting) {
  const plank = kit.has("wall-plank") ? kit.texture("wall-plank") : null;
  return {
    room: look.lambert({ map: painting, emissiveMap: painting, alphaTest: 0.5 }),
    wood: look.lambert({ color: WOOD, side: THREE.DoubleSide }),
    sill: look.lambert({ map: plank, emissiveMap: plank, color: plank ? SILL : 0x8a6a4c }),
    gain: gainOf(painting),
  };
}
