// The hero fixtures: a play snapshot in the shape of docs/heroes.md section 2 with four heroes. This screen is
// "me" (Ana, the host): Roman (a wizard with spells) and Dottie (a fighter in chain mail with a shield) are
// mine, Nettle (a full bag) is Kit's and I cover her while she is away, Nina (a bard) is Sam's: her sheet opens
// with no controls.
//
//   heroState() -> a fresh snapshot      ME: this screen's client id

import { dottie, nettle } from "./hero-martials.js";
import { nina, roman } from "./hero-casters.js";

export const ME = "ana";

const copy = (value) => JSON.parse(JSON.stringify(value));

function holdsOf(sheet) {
  const holds = {};
  const wears = {};
  for (const { slot, item } of sheet.gear.slots) {
    if (!item) continue;
    const held = { item: item.item, skin: item.skin };
    if (slot === "right" || slot === "left") holds[slot] = held;
    else wears[slot] = held;
  }
  return { holds, wears };
}

function figure(id, name, cell, sheet) {
  return {
    id,
    name,
    kind: "person",
    model: `runaway-bestiary/${id}`,
    zone: "dev",
    cell,
    facing: 180,
    side: "hero",
    hp: sheet.hp,
    max_hp: sheet.max_hp,
    ac: sheet.ac,
    ...holdsOf(sheet),
    pack: sheet.gear.pack.map((one) => ({ item: one.item, skin: one.skin })),
    attacks: [],
    sheet: copy(sheet),
  };
}

const seat = (id, hero, owner, ownerName, playedBy, online = true) => ({
  id,
  hero,
  owner,
  owner_name: ownerName,
  played_by: playedBy,
  online,
});

export function heroState() {
  return {
    v: 1,
    seq: 1,
    phase: "play",
    host: ME,
    zone: "dev",
    rest: null,
    fight: null,
    ground: [],
    seats: [
      seat(1, "roman", ME, "Ana", ME),
      seat(2, "dottie-ironmuffin", ME, "Ana", ME),
      seat(3, "nettle-quickpocket", "kit", "Kit", ME, false),
      seat(4, "nina", "sam", "Sam", "sam"),
    ],
    figures: [
      figure("roman", "Roman", [4, 6], roman),
      figure("dottie-ironmuffin", "Dottie Ironmuffin", [6, 6], dottie),
      figure("nettle-quickpocket", "Nettle Quickpocket", [8, 6], nettle),
      figure("nina", "Nina", [10, 6], nina),
    ],
  };
}
