// Where the critters of a zone start (docs/decisions.md section 7). Every screen places them from the same seed (the
// game id and the zone), so both screens show them on the same squares. Pure.
//
//   seedOf(text) -> a whole number from a text ("g-20261118-1530/thimblewick")
//   placeCritters(zone, catalog, seed, blocked = []) -> [critter]
//     zone: the zone file with its `critters` {kind: count}; catalog: content/catalog/critters.json;
//     blocked: the snapshot's map.blocked squares. A kind missing from the catalogue throws (rule 2: no stand-in).
//     critter: {id, kind, moves, n, salt, home: [x, z], at: [x, z], heading}, in squares (a square's middle is
//     x + 0.5); n numbers them in order, salt is the critter's own seed

import { seeded } from "../diorama/scatter.js";
import { groundOf } from "./ground.js";

const MARGIN = 0.25; // a critter rests at least this far inside its square

export function seedOf(text) {
  let h = 2166136261;
  for (let i = 0; i < text.length; i++) {
    h ^= text.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

// `count` squares of `homes`, none twice, drawn with `random`.
function draw(homes, count, random) {
  const left = homes.slice();
  const out = [];
  while (out.length < count && left.length) {
    const at = Math.floor(random() * left.length);
    out.push(left[at]);
    left[at] = left[left.length - 1];
    left.pop();
  }
  return out;
}

function inside(random) {
  return MARGIN + random() * (1 - 2 * MARGIN);
}

export function placeCritters(zone, catalog, seed, blocked = []) {
  const random = seeded(seed);
  random(); // the first number of a seed is close to the seed
  const out = [];
  for (const kind of Object.keys(zone.critters || {}).sort()) {
    const entry = catalog[kind];
    if (!entry)
      throw new Error(`the critter "${kind}" of ${zone.id} is not in content/catalog/critters.json`);
    const ground = groundOf(zone, entry, blocked);
    for (const [x, y] of draw(ground.homes, zone.critters[kind], random)) {
      const at = [x + inside(random), y + inside(random)];
      const n = out.length;
      const salt = Math.floor(random() * 4294967296);
      out.push({
        id: `${kind}-${n}`,
        kind,
        moves: entry.moves,
        n,
        salt,
        home: at,
        at,
        heading: random() * 360,
      });
    }
  }
  return out;
}
