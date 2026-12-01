// A bone named in the catalogue, found in a loaded model. three's glTF loader cleans node names of the characters
// an animation path cannot hold (":" "." "/" "[" "]"), so the catalogue's "tripo::Head_1" is "tripoHead_1" in the
// scene. The name is tried as written, then as the loader wrote it.
//
//   boneNamed(root, name) -> Object3D | undefined

import * as THREE from "../../../vendor/three/three.module.js";

export function boneNamed(root, name) {
  return root.getObjectByName(name) || root.getObjectByName(THREE.PropertyBinding.sanitizeNodeName(name));
}
