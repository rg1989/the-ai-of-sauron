// The top of a cave's rock (web/js/board/diorama/rock-lid.js) wears the walls' rough painting through the sunk look
// (rock-sunk-look.js) and nothing of its own: no painting is drawn for it, and a recipe key the top no longer reads
// is named at load, never silently dropped.
import assert from "node:assert/strict";
import test from "node:test";

import * as THREE from "../../web/vendor/three/three.module.js";
import * as lid from "../../web/js/board/diorama/rock-lid.js";
import { densify } from "../../web/js/board/diorama/rock-top.js";
import { areaOf } from "../../web/js/board/diorama/outline.js";

const WALL = { rough: null, along: 1.6, up: 1.6 }; // the walls' rough painting (terrain.js facesOf)
const BROAD = "float rockMacro = 0.8 + 0.35 * rockFbm(vRoomAt.xz * 0.11 + 4.0);"; // the top's broad tone

function squareLid(recipe) {
  let loop = [
    [0, 0],
    [6, 0],
    [6, 6],
    [0, 6],
  ];
  if (areaOf(loop) > 0) loop = loop.reverse(); // the outer loop of a mass turns the negative way
  return lid.rockLid(densify([loop], 0.5), 2.2, recipe, {}, [], WALL);
}

// The lid's shader as three.js would build it: the Lambert source with its looks chained on.
function compiled(material) {
  const shader = {
    uniforms: {},
    vertexShader: THREE.ShaderLib.lambert.vertexShader,
    fragmentShader: THREE.ShaderLib.lambert.fragmentShader,
  };
  material.onBeforeCompile(shader, null);
  return shader;
}

test("the rock's top draws no painting of its own: the sunk look paints it all", () => {
  const top = squareLid({ id: "cave", top: { tint: "#6a564a" } });
  assert.equal(top.material.map, null, "no painting of the top's own");
  assert.equal(top.material.emissiveMap, null);
  const fragment = compiled(top.material).fragmentShader;
  assert.ok(!fragment.includes("rockTile"), "no tile of a painting nobody sees");
  assert.ok(!fragment.includes("rockSample"));
  assert.ok(
    fragment.includes("diffuseColor.rgb = diffuse * sunkPaint;"),
    "the walls' painting is the top's colour",
  );
  top.geometry.dispose();
  top.material.dispose();
});

test("the top keeps its broad tone, worked out before the painting that uses it", () => {
  const top = squareLid({ id: "cave", top: { tint: "#6a564a" } });
  const fragment = compiled(top.material).fragmentShader;
  const at = fragment.indexOf(BROAD);
  assert.ok(at >= 0, "the same broad tone as before");
  assert.equal(fragment.indexOf(BROAD, at + 1), -1, "worked out once");
  assert.ok(fragment.indexOf("float rockFbm(") < at, "its noise is declared before it");
  assert.ok(at < fragment.indexOf("* rockMacro;"), "and it comes before the painting reads it");
  assert.ok(at < fragment.indexOf("#include <lights_lambert_fragment>"));
  top.geometry.dispose();
  top.material.dispose();
});

test("a top key the lid does not read is named, so a content author never changes a dead key", (t) => {
  assert.deepEqual(lid.unreadTopKeys({ piece: "wall-rock", tint: "#6a564a", tile: 5 }), ["tile"]);
  assert.deepEqual(lid.unreadTopKeys({ piece: "wall-rock", tint: "#6a564a" }), []);
  assert.deepEqual(lid.unreadTopKeys(undefined), []);
  const said = t.mock.method(console, "error", () => {});
  const quiet = squareLid({ id: "cave", top: { tint: "#6a564a" } });
  assert.equal(said.mock.callCount(), 0);
  const loud = squareLid({ id: "cave", top: { tint: "#6a564a", tile: 5 } });
  assert.equal(said.mock.callCount(), 1);
  const message = String(said.mock.calls[0].arguments[0]);
  assert.match(message, /recipe cave/);
  assert.match(message, /top\.tile/);
  for (const mesh of [quiet, loud]) {
    mesh.geometry.dispose();
    mesh.material.dispose();
  }
});
