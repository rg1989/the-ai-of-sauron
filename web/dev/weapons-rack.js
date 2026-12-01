/* global document */
// The rack of web/dev/weapons.html: every generated weapon skin (a "made/" model that is not flat) standing on
// the ground as props.js stands it (its handle at the bottom, its flat side to the camera), as long as a medium
// hero would carry it, with its skin's name on a plate in front.
//   rackSkins(catalog) -> [skin id]
//   buildRack(scene, catalog, at) -> Promise<[{id, x, z}]>   at: {x, z} of the first one; SPACING squares apart

import * as THREE from "../vendor/three/three.module.js";
import { designOf } from "../js/board/figures/designs.js";
import { propOf } from "../js/board/figures/props.js";
import { HEIGHT } from "../js/board/figures/stand.js";

export const SPACING = 1.25;

export function rackSkins(catalog) {
  const made = ([, skin]) => String(skin.model || "").startsWith("made/") && skin.rest !== "flat";
  return Object.entries(catalog.skins)
    .filter(made)
    .map(([id]) => id);
}

function nameTag(text) {
  const canvas = document.createElement("canvas");
  canvas.width = 256;
  canvas.height = 48;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "rgba(20, 16, 12, 0.85)";
  ctx.fillRect(0, 0, 256, 48);
  ctx.fillStyle = "#f1e7d4";
  ctx.font = "bold 22px system-ui, sans-serif";
  ctx.textAlign = "center";
  ctx.fillText(text, 128, 32);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  const plate = new THREE.Mesh(
    new THREE.PlaneGeometry(0.8, 0.15), // upright, facing the camera of the rack's view
    new THREE.MeshBasicMaterial({ map: texture, transparent: true }),
  );
  return plate;
}

export async function buildRack(scene, catalog, at) {
  const placed = [];
  const ids = rackSkins(catalog);
  for (const [i, id] of ids.entries()) {
    const design = designOf(catalog.skins[id]);
    const prop = await propOf(design);
    const x = at.x + i * SPACING;
    prop.scale.setScalar(design.length * HEIGHT.medium);
    prop.position.set(x, 0, at.z);
    const tag = nameTag(id);
    tag.position.set(x, 0.08, at.z + 0.6);
    scene.add(prop, tag);
    placed.push({ id, x, z: at.z });
  }
  return placed;
}
