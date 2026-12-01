// The light of the board's lit things (houses, sets, rock, figures): a sky light, a sun fixed to the world, its
// shadow map, and a shadow catcher over the ground (the painting and the cards are unlit, so the catcher lays the
// shadows on them). The sun's shadow box follows the view: it covers the ground on screen, so the shadow stays sharp
// up close and still covers the zone when it all shows. Ported from the old board3d/light.js without the painted
// ground's light and the quality switch.
//
//   makeLight(stage) -> {apply(preset), frame(view, zone), sky, sun}
//   apply(preset)   a lighting preset (diorama/presets.js)
//   frame(view, {W, H})

import * as THREE from "../../vendor/three/three.module.js";
import { corners } from "./camera.js";
import { ORDER } from "./order.js";

const SUN_FAR = 60; // squares from the look point to the sun
const MARGIN = 3; // squares round the ground on screen: a tall model just off screen still casts onto it
const STEP = 1.25; // the shadow box grows in steps of 25%, so it does not shimmer while the view glides

function makeSun() {
  const sun = new THREE.DirectionalLight(0xfff1d6, 2.4);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.radius = 5;
  sun.shadow.camera.near = 1;
  sun.shadow.camera.far = SUN_FAR * 2;
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.02;
  sun.shadow.camera.layers.enable(1); // the shadow twins of the cards live on layer 1 (diorama/cutouts.js)
  return sun;
}

// The catcher lies on the map only; its shadows fade out over the last squares inside the edge, so they never stop
// in a straight line where the land runs on past it (diorama/beyond-plants.js).
const EDGE_SOFT = 1.5; // squares
const EDGE_AT = "vEdgeAt = (modelMatrix * vec4(transformed, 1.0)).xz;";
const EDGE_FADE = `vec2 edgeIn = min(vEdgeAt, grid - vEdgeAt);
gl_FragColor.a *= smoothstep(0.0, ${EDGE_SOFT.toFixed(1)}, min(edgeIn.x, edgeIn.y));`;

function softAtTheEdge(material, grid) {
  material.onBeforeCompile = (shader) => {
    shader.uniforms.grid = grid;
    shader.vertexShader = `varying vec2 vEdgeAt;\n${shader.vertexShader}`.replace(
      "#include <project_vertex>",
      `#include <project_vertex>\n${EDGE_AT}`,
    );
    shader.fragmentShader = `uniform vec2 grid;\nvarying vec2 vEdgeAt;\n${shader.fragmentShader}`.replace(
      "#include <premultiplied_alpha_fragment>",
      `${EDGE_FADE}\n#include <premultiplied_alpha_fragment>`,
    );
  };
}

function makeCatcher() {
  const material = new THREE.ShadowMaterial({ opacity: 0.38, transparent: true, depthWrite: false });
  const grid = { value: new THREE.Vector2(1, 1) };
  softAtTheEdge(material, grid);
  const shape = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2).translate(0.5, 0, 0.5);
  const catcher = new THREE.Mesh(shape, material);
  catcher.receiveShadow = true;
  catcher.renderOrder = ORDER.marks - 0.5; // under the marks, over the ground; it tests depth, so a wall hides it
  catcher.userData.grid = grid;
  return catcher;
}

// The ground on screen, clamped to the zone: a corner that sees the sky counts as the far edge of the zone.
export function shadowBox(view, size, zone) {
  const seen = corners(view, size);
  const points = seen.every(Boolean)
    ? seen.map((p) => [p.gx, p.gy])
    : [...seen.filter(Boolean).map((p) => [p.gx, p.gy]), [0, 0], [zone.W, 0], [0, zone.H], [zone.W, zone.H]];
  const xs = points.map(([x]) => Math.min(zone.W, Math.max(0, x)));
  const zs = points.map(([, z]) => Math.min(zone.H, Math.max(0, z)));
  const [x0, x1, z0, z1] = [Math.min(...xs), Math.max(...xs), Math.min(...zs), Math.max(...zs)];
  const reach = Math.hypot(x1 - x0, z1 - z0) / 2 + MARGIN;
  const half = Math.pow(STEP, Math.ceil(Math.log(reach) / Math.log(STEP)));
  return { x: Math.round((x0 + x1) / 2), z: Math.round((z0 + z1) / 2), half };
}

export function makeLight(stage) {
  const sky = new THREE.HemisphereLight(0xfff4e0, 0x6b5a48, 1.9);
  const sun = makeSun();
  const catcher = makeCatcher();
  const from = new THREE.Vector3(-10, 26, -10).normalize();
  stage.scene.add(sky, sun, sun.target, catcher);
  let last = "";
  let lastView = "";

  function frame(view, zone) {
    const size = stage.size();
    const viewKey = `${view.x}|${view.y}|${view.yaw}|${view.tilt}|${view.dist}|${size.w}|${size.h}|${zone.W}|${zone.H}`;
    if (viewKey === lastView && last) return;
    lastView = viewKey;
    catcher.scale.set(zone.W, 1, zone.H);
    catcher.userData.grid.value.set(zone.W, zone.H);
    const box = shadowBox(view, size, zone);
    const key = `${box.x}|${box.z}|${box.half}`;
    if (key === last) return;
    last = key;
    sun.target.position.set(box.x, 0, box.z);
    sun.position.set(box.x + from.x * SUN_FAR, from.y * SUN_FAR, box.z + from.z * SUN_FAR);
    sun.target.updateMatrixWorld();
    Object.assign(sun.shadow.camera, { left: -box.half, right: box.half, top: box.half, bottom: -box.half });
    sun.shadow.camera.updateProjectionMatrix();
  }

  function apply(preset) {
    sky.color.setHex(preset.sky.top);
    sky.groundColor.setHex(preset.sky.bottom);
    sky.intensity = preset.sky.strength;
    const sunny = preset.sun.strength > 0.05;
    sun.visible = sunny;
    catcher.visible = sunny;
    sun.color.setHex(preset.sun.colour);
    sun.intensity = preset.sun.strength;
    from.set(...preset.sun.from).normalize();
    catcher.material.opacity = preset.shadow;
    last = ""; // aim the sun again
    lastView = "";
  }

  function dispose() {
    stage.scene.remove(sky, sun, sun.target, catcher);
    catcher.geometry.dispose();
    catcher.material.dispose();
    sun.shadow?.map?.dispose();
  }

  return { apply, frame, dispose, sky, sun };
}
