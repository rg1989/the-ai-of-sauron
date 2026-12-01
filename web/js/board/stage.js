// The stage of the board: one WebGL canvas, one scene, one camera aimed at a view (camera.js), and the frame loop.
// Ported from the old board3d/stage.js without the haze, the quality probe and the "no 3D" note: a frame that throws
// stops the loop and the error stays in the console.
//
//   makeStage(canvas) -> stage
//   stage.scene, stage.camera, stage.renderer, stage.canvas
//   stage.onFrame(fn) -> off      fn(t, dt) runs before each frame is drawn, in the order they were added
//   stage.project(x, y, h) -> {x, y, ppu, depth} | null   a ground point (squares) at height h on the canvas, in CSS
//                                 pixels; ppu: pixels per square there; depth: along the camera's forward axis
//   stage.size() -> {w, h}        the canvas in CSS pixels
//   stage.view() -> {x, y, yaw, tilt, dist}   the view drawn now
//   stage.aim(view)               aim the camera (index.js does it every frame from the rig)
//   stage.resize()                fit the canvas to its parent now (the frame loop does it too)
//   stage.setPost(post)           the soft-focus pass (diorama/post.js) or null
//   stage.setBackdrop(hex)        the colour past the edge of the zone
//   stage.room                    the uniforms of the room light (ground.js room), for diorama/room-light.js
//   stage.start(), stage.stop(), stage.dispose()

import * as THREE from "../../vendor/three/three.module.js";
import { FOV, basis, project } from "./camera.js";

const BACKDROP = 0x0f0c0a;

function makeRenderer(canvas) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  renderer.setClearColor(BACKDROP);
  renderer.info.autoReset = false; // one frame may be 2 renders: the scene, then the post pass
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap; // soft through the sun's shadow radius (light.js)
  return renderer;
}

// The canvas fills its parent; the renderer, the camera and the post pass follow its size.
function makeSizer(canvas, renderer, camera, post) {
  const box = { w: 1, h: 1 };
  function fitPost() {
    const ratio = renderer.getPixelRatio();
    post.now?.resize(Math.round(box.w * ratio), Math.round(box.h * ratio));
  }
  function resize() {
    const parent = canvas.parentElement;
    if (!parent) return;
    const rect = parent.getBoundingClientRect();
    if (!rect.width || !rect.height || (rect.width === box.w && rect.height === box.h)) return;
    box.w = rect.width;
    box.h = rect.height;
    renderer.setSize(rect.width, rect.height, false);
    camera.aspect = rect.width / rect.height;
    camera.updateProjectionMatrix();
    fitPost();
  }
  let observer = null;
  if (typeof ResizeObserver === "function" && canvas.parentElement) {
    observer = new ResizeObserver(resize);
    observer.observe(canvas.parentElement);
  }
  const onResize = () => resize();
  globalThis.addEventListener?.("resize", onResize);
  const dispose = () => {
    observer?.disconnect();
    globalThis.removeEventListener?.("resize", onResize);
  };
  return { box, resize, fitPost, dispose };
}

// The frame loop: each frame runs the frame functions, then draws (through the post pass when there is one).
function makeLoop(draw) {
  const frames = [];
  let request = 0;
  let last = 0;
  function frame(t) {
    request = requestAnimationFrame(frame);
    const dt = last ? Math.min(100, t - last) : 0;
    last = t;
    try {
      for (const fn of [...frames]) fn(t, dt);
      draw();
    } catch (e) {
      stop(); // a frame that throws would throw again 60 times a second
      console.error("board: a frame failed, the board stops", e);
    }
  }
  function start() {
    if (!request) request = requestAnimationFrame(frame);
  }
  function stop() {
    cancelAnimationFrame(request);
    request = 0;
  }
  function onFrame(fn) {
    frames.push(fn);
    return () => {
      const i = frames.indexOf(fn);
      if (i >= 0) frames.splice(i, 1);
    };
  }
  return { start, stop, onFrame, clear: () => (frames.length = 0) };
}

export function makeStage(canvas) {
  const renderer = makeRenderer(canvas);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera((FOV * 180) / Math.PI, 1, 0.1, 2000);
  const post = { now: null };
  const sizer = makeSizer(canvas, renderer, camera, post);
  let view = { x: 0, y: 0, yaw: 0, tilt: 1, dist: 10 };
  const loop = makeLoop(() => {
    renderer.info.reset();
    if (post.now) post.now.render(scene, camera);
    else renderer.render(scene, camera);
  });

  function aim(next) {
    view = next;
    const b = basis(next);
    camera.position.set(...b.eye);
    camera.up.set(...b.up);
    camera.lookAt(next.x, 0, next.y);
  }

  function start() {
    sizer.resize();
    loop.start();
  }

  const onContextLost = (e) => {
    e.preventDefault();
    loop.stop();
    console.error("board: the browser took the WebGL context away");
  };
  canvas.addEventListener("webglcontextlost", onContextLost);

  function dispose() {
    canvas.removeEventListener("webglcontextlost", onContextLost);
    sizer.dispose();
    loop.stop();
    loop.clear();
    post.now?.dispose();
    renderer.dispose();
  }

  return {
    scene,
    camera,
    renderer,
    canvas,
    room: null,
    onFrame: loop.onFrame,
    project: (x, y, h = 0) => project(view, sizer.box, x, y, h),
    size: () => ({ w: sizer.box.w, h: sizer.box.h }),
    view: () => view,
    aim,
    resize: sizer.resize,
    setPost: (next) => {
      post.now = next;
      sizer.fitPost();
    },
    setBackdrop: (hex) => renderer.setClearColor(hex),
    start,
    stop: loop.stop,
    dispose,
  };
}
