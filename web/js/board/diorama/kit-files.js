// The kit's files, fetched once for the page: the index (content/kit/index.json), the recipes
// (content/kit/recipes/<id>.json) and the paintings (art/kit/<file>). A file that does not load is an error that
// names it.
//
//   json(url) -> Promise<object>
//   loadIndex() -> Promise<index>
//   loadRecipes(ids) -> Promise<{id: recipe}>      a recipe the kit does not have is left out: kit.js missing() names it
//   loadPictures(index, ids, anisotropy) -> Promise<Map id -> THREE.Texture>
//   groundUrl(index, zoneId) -> the url of a zone's bare ground painting

import { KIT_ROOT, urlOf } from "./kit.js";
import { retried } from "../retry.js";
import { loadPiece } from "./textures.js";

export const KIT = "/content/kit/";
let index = null;
const recipes = new Map(); // id -> Promise<recipe | null>
const pictures = new Map(); // piece id -> Promise<THREE.Texture>

// A file that does not come (or comes cut off, or does not answer in time) is asked for again before it is an error
// (retry.js).
export function json(url) {
  return retried(async (signal) => {
    const answer = await fetch(url, { signal });
    if (!answer.ok) throw new Error(`${url} did not load: ${answer.status}`);
    return answer.json();
  }, url);
}

export function loadIndex() {
  index ??= json(`${KIT}index.json`).catch((e) => {
    index = null;
    throw e;
  });
  return index;
}

function recipeOf(id) {
  if (!recipes.has(id)) {
    const url = `${KIT}recipes/${id}.json`;
    const loading = retried(
      (signal) => fetch(url, { signal }).then((answer) => (answer.ok ? answer.json() : null)),
      url,
    );
    loading.catch(() => recipes.delete(id));
    recipes.set(id, loading);
  }
  return recipes.get(id);
}

export async function loadRecipes(ids) {
  const loaded = await Promise.all(ids.map(recipeOf));
  return Object.fromEntries(ids.flatMap((id, i) => (loaded[i] ? [[id, loaded[i]]] : [])));
}

function pictureOf(kit, id, anisotropy) {
  if (!pictures.has(id)) {
    const loading = loadPiece(urlOf(kit, id), kit.pieces[id].type, anisotropy);
    loading.catch(() => pictures.delete(id));
    pictures.set(id, loading);
  }
  return pictures.get(id);
}

export async function loadPictures(kit, ids, anisotropy) {
  const unique = [...new Set(ids)];
  const loaded = await Promise.all(unique.map((id) => pictureOf(kit, id, anisotropy)));
  return new Map(unique.map((id, i) => [id, loaded[i]]));
}

export function groundUrl(kit, zoneId) {
  const ground = kit.grounds?.[zoneId];
  if (!ground?.file) throw new Error(`the kit has no ground painting for the zone ${zoneId}`);
  return KIT_ROOT + ground.file;
}
