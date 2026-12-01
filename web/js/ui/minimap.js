// The minimap, bottom right (owner, 2026-11-22: "we do need a minimap", the compass on its corner): the zone's
// ground painting in a round face, the whole zone fitted in, turned with the camera so it reads as the board does.
// It shows only what the party knows: squares never seen are dark, a way out shows once its square is known (red
// when it cannot be taken), and the figures are the snapshot's (it sends only those the party sees).
//
//   fitScale(W, H, size) -> px a square, so the zone fits the face at any turn (its diagonal is the face's width)
//   dotsOf(state, meId) -> [{x, y, kind: "me" | "hero" | "foe" | "other"}]   my hero last, drawn on top
//   exitMarks(exits, state, W) -> [{x, y, shut}]   exits: ui/cells.js exitsOfZone
//   makeMinimap(el, {state(), zone(), exits(), yaw(), meId()}) -> starts drawing into el's canvas every frame

import { shutWhy } from "./clicks.js";
import { knownAt } from "./walkable.js";
import { needleTurn } from "./compass.js";

const DOT = { me: "#7dff9a", hero: "#e8c46a", foe: "#ff5a4a", other: "#d8d2c4" };
const UNKNOWN = "rgba(6, 5, 4, 0.92)";

export function fitScale(W, H, size) {
  return size / Math.hypot(W, H);
}

function myHero(state, meId) {
  const seat = (state.seats || []).find((s) => s.played_by === meId);
  return seat ? seat.hero : null;
}

export function dotsOf(state, meId) {
  const mine = myHero(state, meId);
  const kindOf = (f) =>
    f.id === mine ? "me" : f.side === "hero" ? "hero" : f.side === "foe" ? "foe" : "other";
  const dots = (state.figures || [])
    .filter((f) => Array.isArray(f.cell))
    .map((f) => ({ x: f.cell[0], y: f.cell[1], kind: kindOf(f) }));
  return [...dots.filter((d) => d.kind !== "me"), ...dots.filter((d) => d.kind === "me")];
}

export function exitMarks(exits, state, W) {
  const fog = state.map && state.map.fog;
  return exits
    .filter((exit) => knownAt(fog, W, exit.cell))
    .map((exit) => ({ x: exit.cell[0], y: exit.cell[1], shut: Boolean(shutWhy(exit, state)) }));
}

function drawFog(ctx, fog, W, H) {
  ctx.fillStyle = UNKNOWN;
  for (let y = 0; y < H; y += 1) {
    for (let x = 0; x < W; x += 1) if (!knownAt(fog, W, [x, y])) ctx.fillRect(x, y, 1.02, 1.02);
  }
}

function drawMarks(ctx, state, exits, W, meId) {
  for (const mark of exitMarks(exits, state, W)) {
    ctx.fillStyle = mark.shut ? "#ff4a3a" : "#6ab8ff";
    ctx.fillRect(mark.x + 0.1, mark.y + 0.1, 0.8, 0.8);
  }
  for (const dot of dotsOf(state, meId)) {
    ctx.beginPath();
    ctx.arc(dot.x + 0.5, dot.y + 0.5, dot.kind === "me" ? 1.1 : 0.8, 0, Math.PI * 2);
    ctx.fillStyle = DOT[dot.kind];
    ctx.fill();
    ctx.lineWidth = 0.25;
    ctx.strokeStyle = "#000";
    ctx.stroke();
  }
}

function drawFace(canvas, image, { state, zone, exits, meId }) {
  const ctx = canvas.getContext("2d");
  const size = canvas.width;
  const W = zone.width;
  const H = zone.height;
  const s = fitScale(W, H, size);
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.clearRect(0, 0, size, size);
  ctx.setTransform(s, 0, 0, s, (size - W * s) / 2, (size - H * s) / 2);
  if (image && image.complete && image.naturalWidth) ctx.drawImage(image, 0, 0, W, H);
  drawFog(ctx, state.map && state.map.fog, W, H);
  drawMarks(ctx, state, exits, W, meId);
}

// The painting of the zone shown now, loaded once a zone.
function makeGround(onLoad) {
  const image = new Image();
  image.onload = onLoad;
  let src = null;
  return (zone) => {
    if (zone && zone.groundUrl && zone.groundUrl !== src) image.src = src = zone.groundUrl;
    return image;
  };
}

export function makeMinimap(el, reads) {
  const canvas = el.querySelector("canvas");
  let drawn = { state: null, zone: null, turn: null };
  const ground = makeGround(() => (drawn = { ...drawn, state: null })); // the painting came: draw again
  function frame() {
    const state = reads.state();
    const zone = reads.zone();
    el.hidden = !state || state.phase !== "play" || !zone;
    if (!el.hidden && (state !== drawn.state || zone !== drawn.zone)) {
      drawFace(canvas, ground(zone), { state, zone, exits: reads.exits(), meId: reads.meId() });
      drawn = { ...drawn, state, zone };
    }
    const turn = needleTurn(reads.yaw());
    if (turn !== drawn.turn) el.style.setProperty("--turn", `${turn}deg`);
    drawn.turn = turn;
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}
