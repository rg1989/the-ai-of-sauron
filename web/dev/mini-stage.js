/* global window, document, requestAnimationFrame, performance */
// A small stage for the figures' dev page only (web/dev/figures.html): a plain ground plane with a grid, a
// sky light and a sun with shadows, and an orbit camera (left drag turns, right or shift drag pans, the wheel
// zooms). It has the shape the figures expect of the real stage (web/js/board/figures/index.js):
//   {scene, camera, renderer, canvas, onFrame(fn) -> off, project(x, y, h) -> {x, y, ppu, depth} | null,
//    size() -> {w, h}}
// plus view({x, y, yaw, tilt, dist}) and box(x, y, w, d, h) (an opaque occluder drawn as scenery).

import * as THREE from "../vendor/three/three.module.js";
import { ORDER } from "../js/board/order.js";

function groundTexture(W, H) {
  const px = 32;
  const canvas = document.createElement("canvas");
  canvas.width = W * px;
  canvas.height = H * px;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#6f7d55";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.strokeStyle = "rgba(240, 232, 210, 0.28)";
  ctx.lineWidth = 1;
  for (let x = 0; x <= W; x++) ctx.strokeRect(x * px, 0, 0, canvas.height);
  for (let y = 0; y <= H; y++) ctx.strokeRect(0, y * px, canvas.width, 0);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 8;
  return texture;
}

function ground(W, H) {
  const material = new THREE.MeshStandardMaterial({
    map: groundTexture(W, H),
    roughness: 1,
    depthWrite: false,
  });
  const plane = new THREE.Mesh(new THREE.PlaneGeometry(W, H).rotateX(-Math.PI / 2), material);
  plane.position.set(W / 2, 0, H / 2);
  plane.receiveShadow = true;
  plane.renderOrder = ORDER.ground;
  return plane;
}

function lights(scene, W, H) {
  scene.add(new THREE.HemisphereLight(0xfff4e0, 0x4a4030, 1.5));
  const sun = new THREE.DirectionalLight(0xfff1d6, 2.4);
  sun.position.set(W / 2 - 8, 18, H / 2 + 10);
  sun.target.position.set(W / 2, 0, H / 2);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, {
    left: -W / 2 - 4,
    right: W / 2 + 4,
    top: H / 2 + 4,
    bottom: -H / 2 - 4,
  });
  sun.shadow.camera.updateProjectionMatrix();
  sun.shadow.bias = -0.0005;
  scene.add(sun, sun.target);
}

function orbit(canvas, view, onChange) {
  let drag = null;
  canvas.addEventListener("contextmenu", (e) => e.preventDefault());
  canvas.addEventListener("pointerdown", (e) => {
    drag = { x: e.clientX, y: e.clientY, pan: e.button !== 0 || e.shiftKey };
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener("pointerup", () => (drag = null));
  canvas.addEventListener("pointermove", (e) => {
    if (!drag) return;
    const dx = e.clientX - drag.x;
    const dy = e.clientY - drag.y;
    [drag.x, drag.y] = [e.clientX, e.clientY];
    if (drag.pan) {
      const k = view.dist / 600;
      view.x -= (Math.cos(view.yaw) * dx - Math.sin(view.yaw) * dy) * k;
      view.y -= (-Math.sin(view.yaw) * dx - Math.cos(view.yaw) * dy) * k;
    } else {
      view.yaw -= dx * 0.006;
      view.tilt = Math.min(1.5, Math.max(0.1, view.tilt + dy * 0.005));
    }
    onChange();
  });
  canvas.addEventListener("wheel", (e) => {
    e.preventDefault();
    view.dist = Math.min(80, Math.max(2, view.dist * Math.exp(e.deltaY * 0.0015)));
    onChange();
  });
}

function aim(camera, view) {
  const ct = Math.cos(view.tilt);
  camera.position.set(
    view.x + view.dist * Math.sin(view.yaw) * ct,
    view.dist * Math.sin(view.tilt),
    view.y + view.dist * Math.cos(view.yaw) * ct,
  );
  camera.lookAt(view.x, 0.6, view.y);
}

function projector(camera, canvas) {
  const v = new THREE.Vector3();
  const side = new THREE.Vector3();
  return (x, y, h = 0) => {
    const w = canvas.clientWidth;
    const hgt = canvas.clientHeight;
    v.set(x, h, y).project(camera);
    if (v.z > 1 || v.z < -1) return null;
    side
      .set(1, 0, 0)
      .applyQuaternion(camera.quaternion)
      .add(new THREE.Vector3(x, h, y))
      .project(camera);
    const px = ((v.x + 1) / 2) * w;
    const py = ((1 - v.y) / 2) * hgt;
    const ppu = Math.hypot(((side.x + 1) / 2) * w - px, ((1 - side.y) / 2) * hgt - py);
    const depth = new THREE.Vector3(x, h, y)
      .sub(camera.position)
      .dot(camera.getWorldDirection(new THREE.Vector3()));
    return { x: px, y: py, ppu, depth };
  };
}

export function makeMiniStage(host, W = 30, H = 14) {
  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  const canvas = renderer.domElement;
  canvas.style.display = "block";
  host.appendChild(canvas);
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x2b2622);
  scene.add(ground(W, H));
  lights(scene, W, H);
  const camera = new THREE.PerspectiveCamera(35, 1, 0.1, 400);
  const view = { x: W / 2, y: H / 2, yaw: 0, tilt: 0.5, dist: 24 };
  const fit = () => {
    renderer.setSize(host.clientWidth, host.clientHeight);
    camera.aspect = host.clientWidth / host.clientHeight;
    camera.updateProjectionMatrix();
    aim(camera, view);
  };
  window.addEventListener("resize", fit);
  fit();
  orbit(canvas, view, () => aim(camera, view));
  const frames = new Set();
  const loop = () => {
    const t = performance.now();
    for (const fn of frames) fn(t);
    renderer.render(scene, camera);
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
  return {
    scene,
    camera,
    renderer,
    canvas,
    onFrame(fn) {
      frames.add(fn);
      return () => frames.delete(fn);
    },
    project: projector(camera, canvas),
    size: () => ({ w: canvas.clientWidth, h: canvas.clientHeight }),
    view(next) {
      Object.assign(view, next);
      aim(camera, view);
    },
    box(x, y, w, d, h) {
      const material = new THREE.MeshStandardMaterial({ color: 0x9a8c7a, roughness: 0.9 });
      const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), material);
      mesh.position.set(x, h / 2, y);
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      mesh.renderOrder = ORDER.scenery;
      scene.add(mesh);
      return mesh;
    },
  };
}
