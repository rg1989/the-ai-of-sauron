// Kit paintings on set pieces, so a prop wears the same painted stone, wood and cloth as the walls round it and not
// a flat plastic colour. A part says what paints it (content/kit/sets/<id>.json):
//   "paint": "wall-plank"                         the whole part
//   "paints": {"Stone_Light": "wall-stone"}       by the name of the model's material (the others keep theirs)
//   "paintTall": 1.6                              squares the painting's height covers (default PAINT_TALL): the
//                                                 size of its stones and planks, as on a wall of that height
//   "picture": "notice-board", "crop": [...]      a painting stretched once over a plane part (prims.js)
//
//   PAINT_TALL
//   paintOf(mesh, part) -> the painting id of a mesh of that part, or ""
//   paintedMaterial(material, painting, picture) -> a new material: the painting, the model's colour left out
//   laidOn(shape, mesh, painting, tall) -> the shape (a world copy) with a uv that lays the painting on it by size:
//                                          by its own uv in metres (a shape of prims.js), or else by the face's
//                                          direction in the world, so the stones are as big on every face
//   cropped(texture, crop) -> a texture of that part of the painting

import * as THREE from "../../../vendor/three/three.module.js";

export const PAINT_TALL = 1.6;
const crops = new Map(); // painting uuid and crop -> texture

export function paintOf(mesh, part) {
  if (part.picture) return part.picture;
  const named = part.paints?.[mesh.material?.name];
  return named || part.paint || "";
}

export function cropped(texture, crop) {
  if (!crop) return texture;
  const key = `${texture.uuid}:${crop.join(",")}`;
  if (!crops.has(key)) {
    const copy = texture.clone();
    const [x0, y0, x1, y1] = crop;
    copy.repeat.set(x1 - x0, y1 - y0);
    copy.offset.set(x0, 1 - y1); // a texture's v runs up, a crop's y down
    copy.wrapS = THREE.ClampToEdgeWrapping;
    copy.wrapT = THREE.ClampToEdgeWrapping;
    copy.needsUpdate = true;
    crops.set(key, copy);
  }
  return crops.get(key);
}

export function paintedMaterial(material, painting, picture) {
  const painted = new THREE.MeshStandardMaterial({
    map: painting,
    roughness: 0.92,
    metalness: 0,
    side: material.side,
    alphaTest: picture ? 0.5 : 0,
  });
  painted.name = material.name;
  return painted;
}

function aspectOf(painting) {
  const image = painting.image;
  return image?.width && image?.height ? image.width / image.height : 1.47;
}

// By the face's direction: a face that looks along x shows the painting on z and y, and so on.
function boxUv(shape, size) {
  const at = shape.attributes.position;
  const normal = shape.attributes.normal;
  const uv = new Float32Array(at.count * 2);
  for (let i = 0; i < at.count; i++) {
    const [nx, ny, nz] = [Math.abs(normal.getX(i)), Math.abs(normal.getY(i)), Math.abs(normal.getZ(i))];
    const [x, y, z] = [at.getX(i), at.getY(i), at.getZ(i)];
    let u = x + z;
    let v = y;
    if (ny >= nx && ny >= nz) [u, v] = [x, z];
    else if (nx >= nz) u = z;
    else u = x;
    uv[i * 2] = u / size[0];
    uv[i * 2 + 1] = v / size[1];
  }
  shape.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
}

// A shape of prims.js: its own uv in metres, made squares by how big the mesh stands in the world.
function metreUv(shape, mesh, size) {
  const scale = new THREE.Vector3().setFromMatrixScale(mesh.matrixWorld);
  const k = (scale.x + scale.y + scale.z) / 3; // squares to a metre of this part
  const uv = shape.attributes.uv;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, (uv.getX(i) * k) / size[0], (uv.getY(i) * k) / size[1]);
  uv.needsUpdate = true;
}

const KEEP = new Set(["position", "normal", "uv"]);

export function laidOn(shape, mesh, painting, tall = PAINT_TALL) {
  if (!shape.attributes.normal) shape.computeVertexNormals();
  for (const name of Object.keys(shape.attributes)) if (!KEEP.has(name)) shape.deleteAttribute(name);
  shape.morphAttributes = {}; // painted parts of any model melt into one mesh
  const size = [tall * aspectOf(painting), tall];
  if (mesh.userData.metres && shape.attributes.uv) metreUv(shape, mesh, size);
  else boxUv(shape, size);
  return shape;
}
