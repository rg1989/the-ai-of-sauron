// Which painted card is under a pixel (ported from the old cutouts.js): a card takes the pointer where its picture
// is solid, so a click through an empty part of a tree's crown goes on to what is behind.
//
//   maskOf(texture) -> {w, h, alpha} | null   where a picture is solid, as a small grid of alpha (row 0 at its top)
//   pickCard(items, view, size, px, py, lean) -> {item, depth} | null   the nearest card that covers the pixel
//     items: [{x, z, up, wide, tall, mirror, mask}]; depth counts as a ray's t does (ray.js cardBox)

import { cardBox } from "./ray.js";

const PICK = 0.7; // without its picture's mask, a click counts on this much of a card's width
const MASK_W = 64; // the mask of a picture, in pixels across

function sizeOf(image) {
  const w = image?.naturalWidth || image?.width;
  const h = image?.naturalHeight || image?.height;
  return w && h ? [w, h] : null;
}

function alphaOf(image, w, h) {
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  ctx.drawImage(image, 0, 0, w, h);
  const rgba = ctx.getImageData(0, 0, w, h).data;
  const alpha = new Uint8Array(w * h);
  for (let i = 0; i < alpha.length; i++) alpha[i] = rgba[i * 4 + 3];
  return alpha;
}

export function maskOf(texture) {
  const size = sizeOf(texture?.image);
  if (!size || typeof document === "undefined") return null;
  const h = Math.max(1, Math.round((MASK_W * size[1]) / size[0]));
  try {
    return { w: MASK_W, h, alpha: alphaOf(texture.image, MASK_W, h) };
  } catch {
    return null; // a picture the page may not read: the card takes clicks on the middle of its width
  }
}

// The picture is solid at (u, v) of the card (u: 0 left to 1 right, v: 0 foot to 1 top), or a pixel beside it is:
// a thin signpost still takes a click.
export function solidAt(mask, u, v) {
  const cx = Math.round(u * (mask.w - 1));
  const cy = Math.round((1 - v) * (mask.h - 1));
  for (let dy = -1; dy <= 1; dy++) {
    for (let dx = -1; dx <= 1; dx++) {
      const x = cx + dx;
      const y = cy + dy;
      if (x >= 0 && y >= 0 && x < mask.w && y < mask.h && mask.alpha[y * mask.w + x] >= 128) return true;
    }
  }
  return false;
}

// The card covers the pixel: inside its box, on its picture.
function covers(item, box, px, py) {
  if (py < box.top || py > box.bottom) return false;
  const full = (box.right - box.left) / 2;
  const up = box.bottom > box.top ? (box.bottom - py) / (box.bottom - box.top) : 0; // 0 at the foot, 1 at the top
  const middle = (box.left + box.right) / 2 + box.slant * up; // the card leans out with the perspective
  if (Math.abs(px - middle) > (item.mask ? full : full * PICK)) return false;
  if (!item.mask) return true;
  const across = (px - middle + full) / (2 * full);
  return solidAt(item.mask, item.mirror ? 1 - across : across, up);
}

export function pickCard(items, view, size, px, py, lean) {
  let best = null;
  for (const item of items) {
    const box = cardBox(view, size, item, lean);
    if (!box || !covers(item, box, px, py)) continue;
    if (!best || box.depth < best.depth) best = { item, depth: box.depth };
  }
  return best;
}
