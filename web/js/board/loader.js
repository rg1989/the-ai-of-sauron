// The one glTF loader of the board: every model in art/ is meshopt-compressed, so every load goes through here. A
// model that fails to load, or does not answer in time, is tried again (retry.js) before it is an error, and so is each painting a model
// carries (three's image loaders, which GLTFLoader uses for them): a painting that still does not come is noted, so
// the model that wanted it is an error that names it (set-files.js), never a model shown without its painting.
//
//   gltfLoader() -> GLTFLoader
//   patchImages()                   makes three's image loaders try three times (a TextureLoader uses ImageLoader)
//   lostPictures(prefix) -> [url]   the paintings under that url that did not load in three tries

import * as THREE from "../../vendor/three/three.module.js";
import { GLTFLoader } from "../../vendor/three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "../../vendor/three/addons/libs/meshopt_decoder.module.js";
import { retrying } from "./retry.js";

let loader = null;
const lost = new Set();

// Each image loader of three tries a picture three times; the last failure is noted, then passed on.
export function patchImages() {
  for (const Kind of [THREE.ImageBitmapLoader, THREE.ImageLoader]) {
    const proto = Kind.prototype;
    if (proto.retries) continue;
    const raw = proto.load;
    proto.retries = true;
    proto.load = function load(url, onLoad, onProgress, onError) {
      const noted = (error) => {
        lost.add(url);
        if (onError) onError(error);
      };
      const loaded = (picture) => {
        lost.delete(url);
        if (onLoad) onLoad(picture);
      };
      return retrying(raw.bind(this))(url, loaded, onProgress, noted);
    };
  }
}

export function gltfLoader() {
  if (!loader) {
    patchImages();
    loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
    loader.load = retrying(loader.load.bind(loader));
  }
  return loader;
}

export function lostPictures(prefix) {
  return [...lost].filter((url) => url.includes(prefix));
}
