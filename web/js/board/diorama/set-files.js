// The files of the set pieces (ported from the old set-pieces.js): the sets (content/kit/sets/<id>.json) and the
// models they are made of (art/kit/models/<pack>/, CC0 packs, loaded through the one meshopt loader). A set or a
// model that does not load, a set with no size, or a placed entry that names no set is an error that names it.
//
//   METRE                      squares to a metre of a model (a square is 0.8 m)
//   modelOf(path) -> Promise<scene>    shared by every piece that asks for the same model
//   loadSets(ids) -> Promise<Map id -> set>
//   loadBlockSets(block) -> Promise<{sets, placed}>   the sets a block names in its models and its tiles3d
//   footprintOf(entry, sets) -> {at, size, turn}      in squares, for footprint.js cellsUnder

import { gltfLoader, lostPictures } from "../loader.js";
import { retried } from "../retry.js";
import { setsNamed } from "./tile-models.js";

export const METRE = 1.25;
export const MODELS = "/art/kit/models/";
export const SETS = "/content/kit/sets/";
const models = new Map(); // model path -> Promise<gltf scene>
const sets = new Map(); // set id -> Promise<set>

// A load that failed is forgotten, so the next zone asks for it again.
function remembered(cache, key, loading) {
  cache.set(
    key,
    loading.catch((e) => {
      cache.delete(key);
      throw e;
    }),
  );
  return cache.get(key);
}

export function modelOf(path) {
  if (models.has(path)) return models.get(path);
  const folder = (MODELS + path).replace(/[^/]*$/, "");
  const loading = gltfLoader()
    .loadAsync(MODELS + path)
    .then((gltf) => {
      const lost = lostPictures(folder);
      if (lost.length) throw new Error(`its paintings ${lost.join(", ")} did not load`);
      return gltf.scene;
    })
    .catch((e) => {
      throw new Error(`the kit model ${path} did not load (${e.message || e})`);
    });
  return remembered(models, path, loading);
}

// A set says how big it is, [wide, deep]: without that its footprint cannot be worked out (the server makes the
// same test).
function checked(id, set) {
  const sized = Array.isArray(set?.size) && set.size.length === 2 && set.size.every(Number.isFinite);
  if (!sized) throw new Error(`the kit set ${id} has no size [wide, deep]`);
  if (!Array.isArray(set.parts) || !set.parts.length) throw new Error(`the kit set ${id} has no parts`);
  return set;
}

// Asked for twice more while it does not come (retry.js); a set that is not there is then an error that names it.
async function fetchSet(id) {
  const url = `${SETS}${id}.json`;
  const read = async (signal) => {
    const answer = await fetch(url, { signal });
    return answer.ok ? { set: await answer.json() } : { status: answer.status };
  };
  const { set, status } = await retried(read, url); // the body too is read within a try's time limit
  if (!set) throw new Error(`the kit has no set ${id} (${url}: ${status})`);
  return checked(id, set);
}

function setOf(id) {
  return sets.has(id) ? sets.get(id) : remembered(sets, id, fetchSet(id));
}

export async function loadSets(ids) {
  const unique = [...new Set(ids)];
  const loaded = await Promise.all(unique.map(setOf));
  return new Map(unique.map((id, i) => [id, loaded[i]]));
}

// A placed model is a set: an entry with no set id (a typo such as "sett", or an empty id) is an error.
function setIdOf(entry) {
  if (typeof entry.set === "string" && entry.set !== "") return entry.set;
  throw new Error(`a model entry ${JSON.stringify(entry)} of the zone names no set`);
}

export async function loadBlockSets(block) {
  const placed = block.models || [];
  const ids = [...placed.map(setIdOf), ...setsNamed(block.tiles3d || {})];
  return { sets: await loadSets(ids), placed };
}

export function footprintOf(entry, loaded) {
  const size = loaded.get(entry.set).size;
  const scale = METRE * (entry.scale || 1);
  return { at: entry.at, size: [size[0] * scale, size[1] * scale], turn: entry.turn || 0 };
}
