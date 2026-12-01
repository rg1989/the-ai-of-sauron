// The fight's camera on one screen: when a fight starts and whenever a turn begins, every fighter's whole figure and
// its plate are brought onto the free part of the screen (ui/fight-fit.js), measured from the page parts as they
// stand (ui/free-area.js) when the turn's state is shown, after the turn bar of that turn is painted (play/screen.js:
// the wide bar of my own turn, after-slice critic finding 1); a later turn may come back toward the distance the
// fight opened at, and a fight opens at the play distance (OPEN_ACROSS) when all fit there (critic finding 3: the
// rematch opened a step or two back). A player's own camera is respected: after the player moved, turned or zoomed
// it (W A S D, Q E, a drag, the wheel: the rig's `hand` count, board/camera.js byHand) nothing moves it until the
// next turn begins. A player's own words and the narrator never move it (ui/framing.js).
//
// Once the glide has ended (SETTLE_MS) the plates as the page shows them are checked: plate-crowd.js may hang one a
// row lower, beside or over the head, so one under a page part frames the fighters again with that plate's reach
// (the rematch at 1024 by 768: Nina's plate a row under her base, under her own turn bar).
//
//   makeFightCamera(live, {boxes, plateOf, wait}) -> {turn(state) -> boolean, held() -> boolean, now(state, how)}
//     live: {board, figures, canvas} (ui/board-view.js); board.rig, board.frameTo(view, ms), board.seen(view),
//       board.far(); figures.standOf(id) -> {top, n} | null
//     turn(state): a snapshot is shown; true when a turn began and the fighters were framed (or found in frame)
//     held(): a fight is on and the player has moved the camera since its turn began
//     now(state, how): frame at once as a turn ("turn") or a fight's start ("start") would (scripted checks)
//     boxes() -> the page parts over the canvas (default: pageBoxes), plateOf(id) -> {w, h, box} | null (its plate
//     now, its box in canvas pixels), wait(fn): run fn once the glide has ended (default: SETTLE_MS later)

import { OPEN_ACROSS, distFor } from "../board/camera.js";
import { middleOf } from "../board/figures/stand.js";
import { fighterBox, fitFighters, plateReach, turnBegins } from "./fight-fit.js";
import { freeArea, pageBoxes } from "./free-area.js";

const GLIDE_MS = 700;
const GAP = 10; // px kept clear of each page part
const EDGE = 40; // px kept clear of the canvas's own sides (after-slice critic finding 2: a foe cut off at the edge)
const SETTLE_MS = GLIDE_MS + 500; // the glide and the plates' own ease to their places (plate-ease.js)
const NO_PLATE = { w: 0, h: 0 };

function plateOnPage(id, canvas) {
  const node = document.querySelector(`.fig-plate[data-id="${CSS.escape(id)}"]`);
  if (!node || getComputedStyle(node).display === "none") return null;
  const r = node.getBoundingClientRect();
  const o = canvas.getBoundingClientRect();
  const box = { l: r.left - o.left, t: r.top - o.top, r: r.right - o.left, b: r.bottom - o.top };
  return r.width > 0 && r.height > 0 ? { w: r.width, h: r.height, box } : null;
}

// Each fighter's reach: how far its plate as the page shows it now reaches past its modelled box.
function withReach(fighters, seen, size) {
  return fighters.map((f) => {
    const shown = f.plate && f.plate.box;
    const reach = shown ? plateReach(fighterBox(seen, size, f), shown) : null;
    return reach ? { ...f, reach } : f;
  });
}

// The fighters standing on the board: the middle of the squares each covers in the snapshot (a Large one stands on
// cell + 1, as the board stands it: board/figures/stand.js middleOf), their height from their models. A plate not
// shown now (its figure off the screen) is taken as big as the biggest one shown: its size only, never that plate's
// place on the page, which would stretch this fighter's reach out to the other one.
function fightersOf(state, figures, plateOf) {
  const order = new Set(state.fight.order || []);
  const list = [];
  for (const fig of state.figures || []) {
    const stand = order.has(fig.id) && fig.cell ? figures.standOf(fig.id) : null;
    if (!stand) continue;
    const [x, y] = middleOf(fig.cell, stand.n);
    list.push({ x, y, top: stand.top, n: stand.n, plate: plateOf(fig.id) });
  }
  const biggest = list.reduce((most, f) => (f.plate && f.plate.w > most.w ? f.plate : most), NO_PLATE);
  const borrowed = { w: biggest.w, h: biggest.h };
  return list.map((f) => ({ ...f, plate: f.plate || borrowed }));
}

// Where the rig is going: a glide's end, else where it stands.
function viewOf(rig) {
  const ends = Object.entries(rig.glides || {}).map(([property, g]) => [property, g.to]);
  return { ...rig.now, ...Object.fromEntries(ends) };
}

export function makeFightCamera(
  live,
  {
    boxes = () => pageBoxes(document, live.canvas),
    plateOf = (id) => plateOnPage(id, live.canvas),
    wait = (fn) => setTimeout(fn, SETTLE_MS),
  } = {},
) {
  let before = null; // the fight as its last turn began
  let handAt = 0;
  let base = null; // the distance the fight opened at: a turn comes back toward it, never nearer (ui/fight-fit.js)

  function frame(state, how) {
    const { board, figures } = live;
    const canvas = live.canvas;
    const size = canvas ? { w: canvas.clientWidth, h: canvas.clientHeight } : board.rig.size; // as the page is laid out
    const standing = fightersOf(state, figures, plateOf);
    const fighters = how === "settle" ? withReach(standing, board.seen(board.rig.now), size) : standing;
    const parts = boxes();
    const free = freeArea(size, parts, GAP, EDGE);
    const view = viewOf(board.rig);
    if (how === "start" || base === null) base = Math.min(view.dist, distFor(OPEN_ACROSS, size)); // play distance
    const job = { view, size, free, fighters, far: board.far(), map: board.rig.map, aimed: board.seen };
    const room = { parts, gap: GAP, edge: EDGE };
    const aim = fitFighters({
      ...job,
      ...room,
      always: how === "start",
      base: how === "settle" ? null : base, // the check after the glide only mends, it never comes nearer
    });
    if (aim) board.frameTo(aim, GLIDE_MS);
  }

  // After the glide: the same turn (a later snapshot of it is a new object), a camera the player has not moved; the
  // shown state if it is still that turn.
  function settle(state, fight) {
    if (!before || turnBegins(before, fight) || held()) return;
    const shown = live.shown && live.shown.fight && !turnBegins(live.shown.fight, fight) ? live.shown : state;
    frame(shown, "settle");
  }

  function now(state, how) {
    if (!state || !state.fight || !live.board || !live.figures) return false;
    handAt = live.board.rig.hand || 0;
    frame(state, how);
    const fight = before;
    wait(() => settle(state, fight));
    return true;
  }

  function turn(state) {
    const fight = (state && state.fight) || null;
    const how = turnBegins(fight, before);
    before = fight;
    return how ? now(state, how) : false;
  }

  const held = () => Boolean(before && live.board) && (live.board.rig.hand || 0) !== handAt;
  return { turn, held, now };
}
