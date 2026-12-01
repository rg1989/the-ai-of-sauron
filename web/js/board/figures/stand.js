// How a figure stands on the board: its height by size, a model's scale to fit its squares, the squares it
// covers, the facing of a move and the short-way turn. Pure: no three.js and no DOM. Ported from the old
// board3d/stand.js.
//
// A yaw is a turn about the up axis, in radians, as three.js turns an object: 0 faces south (+Z, toward the
// opening camera), PI / 2 faces east (+X). The snapshot's `facing` is in degrees on the compass: 0 north, 90
// east, 180 south.
//
//   HEIGHT                               a figure's height in squares, by its size word (figures.json "size")
//   heightOf(size, tall) -> squares       tall: its height beside others of its size (figures.json "tall")
//   modelScale(size, n, dims, tall) -> k  dims: {h, w} of a model as loaded; k makes it the height of its
//                                         size, or smaller when its footprint would then be wider than FIT
//                                         times its squares
//   spanOf(size) -> squares a side       middleOf(cell, n) -> [x, z] the middle of the squares it covers
//   yawOfFacing(degrees) -> yaw          facing(dx, dz) -> yaw | null (null: no move)
//   turnBetween(from, to) -> radians the short way round; turnAt(from, to, part) -> yaw, slow at both ends
//   topHeight(h, grow, down) -> squares  the top of the figure over its feet: a down figure lies low (DOWN_TOP)

import { eased } from "./motion.js";

export const DOWN_TOP = 0.35; // of its height: the top of a figure lying down (slumped or tipped over)

export function topHeight(h, grow = 1, down = false) {
  return h * grow * (down ? DOWN_TOP : 1);
}

export const HEIGHT = { tiny: 0.7, small: 1.1, medium: 1.5, large: 2.1, huge: 2.7, gargantuan: 3.4 };
const SPAN = { tiny: 1, small: 1, medium: 1, large: 2, huge: 3, gargantuan: 4 };
export const FIT = 1.1;

export function heightOf(size, tall = 1) {
  if (!HEIGHT[size]) throw new Error(`a figure needs a known size, not "${size}"`);
  return HEIGHT[size] * tall;
}

export function modelScale(size, n, dims, tall = 1) {
  if (!(dims.h > 0)) return 1;
  const k = heightOf(size, tall) / dims.h;
  const widest = FIT * n;
  return dims.w * k > widest ? widest / dims.w : k;
}

export function spanOf(size) {
  if (!SPAN[size]) throw new Error(`a figure needs a known size, not "${size}"`);
  return SPAN[size];
}

export function middleOf(cell, n = 1) {
  return [cell[0] + n / 2, cell[1] + n / 2];
}

export function turnBetween(from, to) {
  const round = 2 * Math.PI;
  const turn = ((((to - from + Math.PI) % round) + round) % round) - Math.PI; // in [-PI, PI)
  return turn === -Math.PI ? Math.PI : turn;
}

export function yawOfFacing(degrees) {
  return turnBetween(0, ((180 - degrees) * Math.PI) / 180);
}

export function facing(dx, dz) {
  if (Math.hypot(dx, dz) < 1e-6) return null;
  return Math.atan2(dx, dz);
}

export function turnAt(from, to, part) {
  return from + turnBetween(from, to) * eased(part);
}
