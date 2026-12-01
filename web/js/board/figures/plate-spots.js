// The places a name plate may take round its figure, pure (plate-crowd.js chooses one). A place is a key
// "side:row:shift":
//   below   just under the front edge of the base, then rows further down
//   above   just over the head, then rows further up
//   beside  level with the middle of the body, left or right of it (then a row up, a row down)
// and a sideways step: 0 none, 1 and 2 a little left and right (the plate still spans its figure's point), 3 and
// 4 clear of the body on the left and right, 5 and 6 one plate further out. A plate that does not touch its
// figure's point is tied to it (labels.js draws the line); its point is then where the line meets the figure.
//
//   placesOf(item) -> [{key, where, row, shift, box, point, ends, tied, across}]   every place to try, worked
//                                      out once a frame; ends: the points a tie may end on, its own first;
//                                      across: px sideways from the side's first place (a far place costs more)
//   spotBox(item, key) -> {l, t, r, b}
//   anchorOf(item, key) -> {x, y}      where the plate's tie meets its figure (head, body or base front)
//   isTied(item, key) -> bool
//   bodyBox(item) -> {l, t, r, b, lean, y0}   the figure's body on the screen, which other plates keep off
//   screenBoxes(item) -> [{l, t, r, b, lean, y0}] what it hides of the figures behind it, its head and its body
//                                      (a tie end there is not seen); both lean as the figure does on the screen
//                                      (plate-boxes.js)
//   parse(key) -> {where, row, shift}
//     item: {foot: {x, y, ppu}, top: {x, y} | null, head: {x, y} | null, width, height, speaking}
//     head: the middle of the head as the board sees it this frame (it ducks in a hit); without it a tie from over
//     the head ends HEAD under the top point; slim: the figure has a head of its own, narrower than its body (a
//     rigged figure; a book or a statue is as wide at the top as below)

import { leaning } from "./plate-boxes.js";

export const BODY = 0.34; // of a square either side of the middle: the body a plate must not cover
export const PAD = 3; // px of air round a body
const GAP_BELOW = 3; // px between the base's front edge and a plate under it
const GAP_ABOVE = 6; // px between the head and a plate over it
const ROW_GAP = 3; // px between two rows of plates
const ROWS = 4;
const STEPS = 7;
const MIDDLE = 0.45; // of the way from the head down to the base front: the body's middle on the screen
const INSIDE = 0.5; // of the body's half width: where a tie from beside meets the body
const HEAD = 0.15; // of a square under the point over the head: where a tie from above meets a head not given
const HEAD_ROOM = 0.12; // of a square over that point that a body still covers (ears, horns, a hat)
const MODEL_TOP = 0.4; // of the way from the point over the head to the middle of the head: the model's top
const SHOULDERS = 0.3; // of that way again, under the middle of the head: the shoulders (and long hair)
const HIDES_HEAD = 0.16; // of a square either side of the middle: the head that hides what is behind it
const HIDES_BODY = 0.26; // ...the body under the shoulders

export function parse(key) {
  const [where, row, shift] = key.split(":");
  return { where, row: Number(row), shift: Number(shift) };
}

const half = (item) => item.foot.ppu * BODY;

function topOf(item) {
  return item.top || { x: item.foot.x, y: item.foot.y - item.foot.ppu };
}

function middleOf(item) {
  const top = topOf(item);
  return { x: (top.x + item.foot.x) / 2, y: top.y + (item.foot.y - top.y) * MIDDLE };
}

// The sideways step of a place, in px (left is negative).
function shiftOf(item, shift) {
  const beside = half(item) + item.width / 2 + PAD * 2;
  const steps = [0, 0.4 * item.width, beside, beside + item.width + 4];
  const size = steps[Math.ceil(shift / 2)];
  return shift % 2 === 1 ? -size : size;
}

function pointAt(item, where, shift) {
  if (where === "below") return { x: item.foot.x, y: item.foot.y };
  if (where === "above") return { ...topOf(item) };
  const middle = middleOf(item);
  const side = shift % 2 === 1 ? -1 : 1;
  return { x: middle.x + side * half(item) * INSIDE, y: middle.y };
}

function rowStep(item, where, row) {
  const step = item.height + ROW_GAP;
  if (where !== "beside") return row * step;
  return [0, -step, step][row];
}

function boxAt(item, where, row, shift) {
  const point = where === "beside" ? middleOf(item) : pointAt(item, where, shift);
  const x = point.x + shiftOf(item, shift);
  const step = rowStep(item, where, row);
  let t = point.y - item.height / 2 + step;
  if (where === "below") t = point.y + GAP_BELOW + step;
  if (where === "above") t = point.y - GAP_ABOVE - step - item.height;
  return { l: x - item.width / 2, r: x + item.width / 2, t, b: t + item.height };
}

function tiedAt(item, where, row, shift) {
  return where === "beside" || row > 0 || Math.abs(shiftOf(item, shift)) >= item.width / 2 - 4;
}

function headOf(item) {
  if (item.head) return { x: item.head.x, y: item.head.y };
  const top = topOf(item);
  return { x: top.x, y: top.y + item.foot.ppu * HEAD };
}

// Where a tie meets the figure: on its head, on its body, or at the front of its base.
function tieEnd(item, where, shift) {
  if (where === "above") return headOf(item);
  return pointAt(item, where, shift);
}

// The points a tie may end on, its own first: when that one is behind a nearer figure, the head, the middle of
// the body or the base front may still be seen (plate-crowd.js picks).
function endsOf(item, where, shift) {
  const middle = middleOf(item);
  const all = [tieEnd(item, where, shift), headOf(item), middle, { x: item.foot.x, y: item.foot.y }];
  return all.filter((p, i) => all.findIndex((q) => q.x === p.x && q.y === p.y) === i);
}

// px sideways from the first place of its side: next to the body costs less than a plate further out.
function acrossOf(item, where, shift) {
  const out = Math.abs(shiftOf(item, shift));
  return where === "beside" ? out - Math.abs(shiftOf(item, 3)) : out;
}

export function anchorOf(item, key) {
  const { where, shift } = parse(key);
  return tieEnd(item, where, shift);
}

export function spotBox(item, key) {
  const { where, row, shift } = parse(key);
  return boxAt(item, where, row, shift);
}

export function isTied(item, key) {
  const { where, row, shift } = parse(key);
  return tiedAt(item, where, row, shift);
}

// What a figure hides of the figures behind it: a column as wide as its head from the top of its head (the air
// over a head, which bodyBox keeps plates off, hides nothing) to its feet, and its body under the shoulders.
// Narrower than bodyBox: a tie end must be seen to be on its figure, and a dashed tie stops close to the
// silhouette in front. Both lean with the figure, from its base front to its head (plate-boxes.js).
export function screenBoxes(item) {
  const top = topOf(item);
  const head = item.head || { x: top.x, y: top.y + item.foot.ppu * HEAD };
  const t = top.y + (head.y - top.y) * MODEL_TOP;
  const shoulders = head.y + (head.y - top.y) * SHOULDERS;
  const foot = [item.foot.x, item.foot.y];
  const box = (k, from) => leaning(item.foot.ppu * k, from, item.foot.y, foot, [head.x, head.y]);
  return [
    box(item.slim ? HIDES_HEAD : HIDES_BODY, t), // to the feet: no seam at the shoulders
    box(HIDES_BODY, shoulders),
  ];
}

// The figure's body, leaning with it from its base front to its top.
export function bodyBox(item) {
  const top = topOf(item);
  const t = top.y - item.foot.ppu * HEAD_ROOM;
  return leaning(half(item), t, item.foot.y, [item.foot.x, item.foot.y], [top.x, top.y]);
}

function keyTable(sides) {
  const out = [];
  const add = (where, row, shift) => out.push({ key: `${where}:${row}:${shift}`, where, row, shift });
  for (let row = 0; row < ROWS; row++) {
    for (const where of sides) for (let shift = 0; shift < STEPS; shift++) add(where, row, shift);
  }
  for (let row = 0; row < 3; row++) for (let shift = 3; shift < STEPS; shift++) add("beside", row, shift);
  return out;
}

const KEYS = keyTable(["below", "above"]);

// The speaking plate tries the same places; plate-crowd.js makes every place but over the head cost more.
export function placesOf(item) {
  return KEYS.map(({ key, where, row, shift }) => ({
    key,
    where,
    row,
    shift,
    box: boxAt(item, where, row, shift),
    point: tieEnd(item, where, shift),
    ends: endsOf(item, where, shift),
    tied: tiedAt(item, where, row, shift),
    across: acrossOf(item, where, shift),
  }));
}
