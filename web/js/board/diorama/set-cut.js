// The tall set pieces a close camera takes away (cutaway.js): each one that says "cut": true in its set is a batch
// of its own (set-pieces.js), and fades out whole, never cut into, while it stands between the eye and the look
// point.
//
//   cutPieces(root, cuts, t)   root: the set pieces' batches; cuts(box, was) -> bool (cut-view.js); t: ms
//   fadeBatch(batch, fade)     a batch faded out that much (0: whole, 1: gone), its materials see-through meanwhile

import { fadeStep } from "./cutaway.js";

// A tall piece (a set that says "cut": true: the maypole, a stage backdrop, a stall) between a close camera and its
// look point fades out whole, and back in when the camera moves on (cutaway.js).
export function cutPieces(root, cuts, t) {
  const dt = Math.min(100, Math.max(0, t - (root.userData.cutAt ?? t)));
  root.userData.cutAt = t;
  for (const batch of root.children) {
    const box = batch.userData.cutBox;
    if (!box) continue;
    const before = batch.userData.fade;
    batch.userData.fade = fadeStep(before, cuts(box, before > 0.5), dt);
    if (batch.userData.fade !== before) fadeBatch(batch, batch.userData.fade);
  }
}

export function fadeBatch(batch, fade) {
  batch.visible = fade < 1;
  for (const mesh of batch.children) {
    const material = mesh.material;
    const fading = fade > 0;
    if (material.transparent !== fading) {
      material.transparent = fading;
      material.depthWrite = !fading;
      material.needsUpdate = true;
    }
    material.opacity = 1 - fade;
  }
}
