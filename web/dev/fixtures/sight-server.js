// The fake server of web/dev/sight.html: a snapshot of Thimblewick with Roman (my hero) and two foes, and the answer
// of GET /api/watch?id=<figure> (docs/sight-and-sneak.md section 4) worked out roughly as the real server will: the
// cone at full sight and the 2-square hearing ring (`sees`), the near half of the cone (`sneak`), the squares it
// reaches in `speed` steps round what blocks (`walks`). A stand-in for looks only: the page itself never computes a
// shape; only this fake does, so the overlay can be looked at before the server has it.
//
//   sightState(sneaking = false) -> the snapshot
//   watchOf(zone, state, id) -> {id, facing, cone, sight, speed, sees, sneak, walks} | null (a hero, or none)

import { walkableAt } from "../../js/ui/walkable.js";

const HEAR = 2;
// What blocks sight, as game/content/model.py SIGHT_BLOCKING says (a closed door too).
const SIGHT_BLOCKING = new Set(
  "wall cave-wall tree pillar statue bookshelf door-closed window door".split(" "),
);

function blocksSight(zone, [x, y]) {
  return SIGHT_BLOCKING.has((zone.legend || {})[(zone.rows[y] || "")[x]]);
}

function figure(id, name, model, side, cell, extra = {}) {
  return {
    id,
    name,
    kind: "person",
    model,
    zone: "thimblewick",
    cell,
    facing: 180,
    side,
    hp: 9,
    max_hp: 9,
    holds: {},
    wears: {},
    status: "here",
    marks: [],
    ...extra,
  };
}

export function sightState(sneaking = false) {
  return {
    v: 1,
    phase: "play",
    zone: "thimblewick",
    host: "dev",
    seats: [{ id: 1, hero: "roman", owner: "dev", played_by: "dev", owner_name: "Dev", online: true }],
    figures: [
      figure("roman", "Roman", "runaway-bestiary/roman", "hero", [22, 19], { sneaking, facing: 90 }),
      figure("nib", "Nib", "runaway-bestiary/nib", "foe", [31, 14], {
        facing: 225,
        sight: 6,
        cone: 180,
        speed: 6,
      }),
      figure("gorp", "Gorp", "runaway-bestiary/gorp", "foe", [26, 26], {
        facing: 270,
        sight: 6,
        cone: 120,
        speed: 5,
      }),
    ],
    ground: [],
    map: { doors_open: [], fog: null },
    fight: null,
    replies: [],
  };
}

// The angle (degrees) between the figure's facing (0 north, 90 east, 180 south) and the way to the square.
function offFacing(facing, dx, dy) {
  const toward = (Math.atan2(dx, -dy) * 180) / Math.PI;
  const off = Math.abs(((((toward - facing) % 360) + 540) % 360) - 180);
  return off;
}

// A straight line between square middles that crosses no square that blocks sight (a rough line of sight).
function clearLine(zone, from, to) {
  const steps = Math.max(Math.abs(to[0] - from[0]), Math.abs(to[1] - from[1])) * 2;
  for (let i = 1; i < steps; i += 1) {
    const x = Math.floor(from[0] + 0.5 + ((to[0] - from[0]) * i) / steps);
    const y = Math.floor(from[1] + 0.5 + ((to[1] - from[1]) * i) / steps);
    const end = x === to[0] && y === to[1];
    if ((x !== from[0] || y !== from[1]) && !end && blocksSight(zone, [x, y])) return false;
  }
  return true;
}

function sightSquares(zone, state, f) {
  const sees = [];
  const sneak = [];
  const near = Math.ceil(f.sight / 2);
  for (let y = 0; y < zone.height; y += 1) {
    for (let x = 0; x < zone.width; x += 1) {
      const dx = x - f.cell[0];
      const dy = y - f.cell[1];
      if ((!dx && !dy) || !walkableAt(zone, state, [x, y])) continue;
      const far = Math.hypot(dx, dy);
      const inCone = offFacing(f.facing, dx, dy) <= f.cone / 2;
      const heard = far <= HEAR; // as the crow flies, like the server
      if (!(inCone && far <= f.sight) && !heard) continue;
      if (!clearLine(zone, f.cell, [x, y])) continue;
      sees.push([x, y]);
      if (inCone && far <= near) sneak.push([x, y]);
    }
  }
  return { sees, sneak };
}

// Every square it reaches in `speed` steps (diagonals too), round what blocks and the other figures.
function walkSquares(zone, state, f) {
  const taken = new Set(state.figures.filter((o) => o.id !== f.id).map((o) => o.cell.join(",")));
  const seen = new Set([f.cell.join(",")]);
  let edge = [f.cell];
  const walks = [];
  for (let step = 0; step < f.speed; step += 1) {
    const next = [];
    for (const [x, y] of edge) {
      for (const [dx, dy] of [-1, 0, 1].flatMap((a) => [-1, 0, 1].map((b) => [a, b]))) {
        const cell = [x + dx, y + dy];
        const key = cell.join(",");
        if (seen.has(key) || taken.has(key) || !walkableAt(zone, state, cell)) continue;
        seen.add(key);
        next.push(cell);
        walks.push(cell);
      }
    }
    edge = next;
  }
  return walks;
}

export function watchOf(zone, state, id) {
  const f = state.figures.find((one) => one.id === id);
  if (!f || f.side === "hero" || !zone) return null;
  const { sees, sneak } = sightSquares(zone, state, f);
  const walks = walkSquares(zone, state, f);
  return { id, facing: f.facing, cone: f.cone, sight: f.sight, speed: f.speed, sees, sneak, walks };
}
