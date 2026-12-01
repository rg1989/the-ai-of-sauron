// The line pictures of the 2D cartoon (toon-plan.js STRIPS), drawn on a canvas: a slash's crescent swoosh, a
// stab's streak with a star at its point, a bow's twang, the speed lines of a whoosh. Each draws one frame of
// its strip, in a square of `s` px whose top left is the canvas origin: an ink outline round two tones, flat
// colours as a storybook draws them.
//
//   STROKES[name](ctx, s, i, n)    i: the frame, n: the strip's frames
//   INK, inked(ctx, s, fill, wide)  the outline colour; fill a path, then outline it in ink

export const INK = "#2a1a12";
const CREAM = "#fffbec";
const STEEL = "#9fd0f2";
const GOLD = "#ffd93d";
const EMBER = "#ff8a1f";

export function inked(ctx, s, fill, wide = 0.03) {
  ctx.fillStyle = fill;
  ctx.fill();
  ctx.lineWidth = s * wide;
  ctx.lineJoin = "round";
  ctx.strokeStyle = INK;
  ctx.stroke();
}

// A crescent along an arc from u = from to u = to (0 to 1 of its sweep), thickest in its middle.
function crescent(ctx, at, from, to) {
  const { x, y, r, a0, a1, w } = at;
  const steps = 24;
  const point = (u, side) => {
    const a = a0 + (a1 - a0) * u;
    const half = (w * Math.pow(Math.sin(Math.PI * u), 0.6)) / 2;
    const rr = r + side * half;
    return [x + Math.cos(a) * rr, y + Math.sin(a) * rr];
  };
  ctx.beginPath();
  for (let k = 0; k <= steps; k++) ctx.lineTo(...point(from + ((to - from) * k) / steps, 1));
  for (let k = steps; k >= 0; k--) ctx.lineTo(...point(from + ((to - from) * k) / steps, -1));
  ctx.closePath();
}

function slash(ctx, s, i, n) {
  const head = Math.min(1, (i + 1) / 3.2);
  const tail = Math.max(0, (i - 2.5) / (n - 1.5));
  const thin = 1 - Math.max(0, (i - 3) / n) * 0.7;
  const arc = {
    x: s * 0.5,
    y: s * 0.86,
    r: s * 0.5,
    a0: Math.PI * 1.1,
    a1: Math.PI * 1.9,
    w: s * 0.2 * thin,
  };
  if (i < 4) speedArcs(ctx, s, arc, head, i);
  crescent(ctx, arc, tail, head);
  inked(ctx, s, CREAM);
  crescent(ctx, { ...arc, r: arc.r - arc.w * 0.16, w: arc.w * 0.42 }, tail + (head - tail) * 0.2, head);
  ctx.fillStyle = STEEL;
  ctx.fill();
}

// Thin ink arcs outside the crescent: the stroke's speed.
function speedArcs(ctx, s, arc, head, i) {
  ctx.strokeStyle = INK;
  ctx.lineCap = "round";
  ctx.globalAlpha = 0.75 - i * 0.15;
  ctx.lineWidth = s * 0.014;
  for (const [out, from] of [
    [0.75, 0.15],
    [1.15, 0.3],
  ]) {
    ctx.beginPath();
    const a = arc.a0 + (arc.a1 - arc.a0) * from;
    const b = arc.a0 + (arc.a1 - arc.a0) * head * 0.85;
    if (b > a) ctx.arc(arc.x, arc.y, arc.r + arc.w * out, a, b);
    ctx.stroke();
  }
  ctx.globalAlpha = 1;
}

export function star(ctx, s, x, y, r, points = 4) {
  ctx.beginPath();
  for (let k = 0; k < points * 2; k++) {
    const a = (k / (points * 2)) * Math.PI * 2 - Math.PI / 2;
    const rr = k % 2 ? r * 0.36 : r;
    ctx.lineTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr);
  }
  ctx.closePath();
}

function stab(ctx, s, i, n) {
  const head = s * (0.3 + 0.6 * Math.min(1, (i + 1) / 3));
  const tail = s * (0.06 + 0.7 * Math.max(0, (i - 3) / (n - 3)));
  const y = s * 0.5;
  const wide = s * 0.075 * (1 - Math.max(0, (i - 4) / n) * 0.6);
  ctx.beginPath();
  ctx.moveTo(tail, y);
  ctx.quadraticCurveTo((tail + head) / 2, y - wide * 0.7, head, y - wide / 2);
  ctx.lineTo(head + wide * 0.7, y);
  ctx.lineTo(head, y + wide / 2);
  ctx.quadraticCurveTo((tail + head) / 2, y + wide * 0.7, tail, y);
  inked(ctx, s, CREAM);
  ctx.fillStyle = STEEL;
  ctx.fillRect(tail + (head - tail) * 0.35, y - wide * 0.12, (head - tail) * 0.6, wide * 0.24);
  const pop = [0, 0.4, 1.15, 1, 0.85, 0.6, 0.4, 0.2][i] ?? 0;
  if (pop <= 0) return;
  star(ctx, s, head + wide * 0.7, y, s * 0.2 * pop);
  inked(ctx, s, GOLD, 0.025);
  star(ctx, s, head + wide * 0.7, y, s * 0.09 * pop);
  ctx.fillStyle = EMBER;
  ctx.fill();
}

// Curved lines either side of the bow, shaking: a "))" and a "((".
function twang(ctx, s, i) {
  const shake = (i % 2 ? 1 : -1) * s * 0.03 * (1 - i / 7);
  ctx.lineCap = "round";
  for (const side of [-1, 1]) {
    for (const k of [0, 1]) {
      const x = s * 0.5 + side * (s * (0.2 + k * 0.13) + shake);
      const r = s * (0.18 + k * 0.08);
      const a = side > 0 ? 0 : Math.PI;
      for (const [colour, wide] of [
        [INK, 0.095],
        [CREAM, 0.05],
      ]) {
        ctx.beginPath();
        ctx.arc(x - side * r, s * 0.5, r, a - 0.75, a + 0.75);
        ctx.strokeStyle = colour;
        ctx.lineWidth = s * wide;
        ctx.stroke();
      }
    }
  }
}

// Speed lines along +x (the head is on the right), fading to the tail.
function whoosh(ctx, s) {
  const lines = [
    [0.36, 0.95, 0.05],
    [0.46, 0.7, 0.07],
    [0.56, 0.85, 0.06],
    [0.65, 0.55, 0.04],
  ];
  ctx.lineCap = "round";
  for (const [y, long, wide] of lines) {
    const x0 = s * (1 - long);
    for (const [colour, clear, extra] of [
      [INK, "rgba(42,26,18,0)", 1.8],
      [CREAM, "rgba(255,251,236,0)", 1],
    ]) {
      const fade = ctx.createLinearGradient(x0, 0, s * 0.98, 0);
      fade.addColorStop(0, clear);
      fade.addColorStop(0.6, colour);
      fade.addColorStop(1, colour);
      ctx.strokeStyle = fade;
      ctx.lineWidth = s * wide * extra * 0.75; // bold: thin lines broke up at play distance
      ctx.beginPath();
      ctx.moveTo(x0, s * y);
      ctx.lineTo(s * 0.97, s * y);
      ctx.stroke();
    }
  }
}

export const STROKES = { slash, stab, twang, whoosh };
