// The soft edge of the fog of war. Pure: no three.js, no DOM.
//
// The server's fog is one bit a square, so a texture of one texel a square shows the edge of sight as square steps.
// The goals are made SCALE times finer and blurred (three box blurs each way: close to a bell curve), so the edge
// follows a smooth curve and fades over one to two squares (fog.js reads this field).
//
//   SCALE                              texels a square, each way
//   softGoals(goals, W, H) -> Uint8Array(W * SCALE * H * SCALE * 4)   goals: fog-bits.js goalsOf (byte 0 seen, byte 1
//                                      known); byte 3 is 255. Past the map's edge counts as the edge square.

export const SCALE = 4;
const REACH = 2; // texels each box blur reaches each way (three of them: about 1.4 squares of soft edge in all)
const PASSES = 3;

// One channel of the goals, SCALE times finer (each square's texels all its value).
function finer(goals, W, H, channel) {
  const w = W * SCALE;
  const out = new Float32Array(w * H * SCALE);
  for (let y = 0; y < H * SCALE; y++) {
    const row = Math.floor(y / SCALE) * W;
    for (let x = 0; x < w; x++) out[y * w + x] = goals[(row + Math.floor(x / SCALE)) * 4 + channel];
  }
  return out;
}

// A box blur along one line of `count` values, `stride` apart from `start`; the ends repeat past the edge.
function blurLine(field, start, stride, count, line) {
  for (let i = 0; i < count; i++) line[i] = field[start + i * stride];
  const width = 2 * REACH + 1;
  let sum = 0;
  for (let k = -REACH; k <= REACH; k++) sum += line[Math.min(count - 1, Math.max(0, k))];
  for (let i = 0; i < count; i++) {
    field[start + i * stride] = sum / width;
    sum += line[Math.min(count - 1, i + REACH + 1)] - line[Math.max(0, i - REACH)];
  }
}

function blurred(field, w, h) {
  const line = new Float32Array(Math.max(w, h));
  for (let pass = 0; pass < PASSES; pass++) {
    for (let y = 0; y < h; y++) blurLine(field, y * w, 1, w, line);
    for (let x = 0; x < w; x++) blurLine(field, x, w, h, line);
  }
  return field;
}

export function softGoals(goals, W, H) {
  const w = W * SCALE;
  const h = H * SCALE;
  const seen = blurred(finer(goals, W, H, 0), w, h);
  const known = blurred(finer(goals, W, H, 1), w, h);
  const out = new Uint8Array(w * h * 4);
  for (let i = 0; i < w * h; i++) {
    out[i * 4] = Math.round(seen[i]);
    out[i * 4 + 1] = Math.round(known[i]);
    out[i * 4 + 3] = 255;
  }
  return out;
}
