// A catalogue bone whose name has characters the glTF loader drops ("tripo::Head_1") is still found.
import { test } from "node:test";
import assert from "node:assert/strict";
import * as THREE from "../../web/vendor/three/three.module.js";
import { boneNamed } from "../../web/js/board/figures/bone-name.js";

function rig() {
  const root = new THREE.Group();
  const head = new THREE.Bone();
  head.name = THREE.PropertyBinding.sanitizeNodeName("tripo::Head_1");
  const hand = new THREE.Bone();
  hand.name = "R_Hand";
  root.add(head, hand);
  return { root, head, hand };
}

test("a plain bone name is found as written", () => {
  const { root, hand } = rig();
  assert.equal(boneNamed(root, "R_Hand"), hand);
});

test("a name with colons is found as the loader wrote it", () => {
  const { root, head } = rig();
  assert.equal(head.name, "tripoHead_1");
  assert.equal(boneNamed(root, "tripo::Head_1"), head);
});

test("a bone that is not there is not found", () => {
  assert.equal(boneNamed(rig().root, "Tail"), undefined);
});
