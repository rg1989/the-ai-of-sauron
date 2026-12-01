// The heroes of web/dev/weapons.html: every ready hero in a row with what its own file holds, and what each one
// could hold instead (its kit's weapons and shield). Pure: no three.js and no DOM.
//   HEROES                                   the ids of content/heroes/
//   kitOf(hero, catalog) -> [{item, skin}]   its weapons and shield, each look once (the hero's own skin kept)
//   holdsWith(hero, catalog, held) -> holds  its own holds with `held` put in that skin's hand: a two-handed
//                                            weapon or a bow leaves the other hand empty
//   stateOf(catalog, heroes, only) -> snapshot   only: one hero's id, or null for all of them on a diagonal

export const HEROES = [
  "roman",
  "ozzie-puddlegum",
  "pyrrick-kettlescale",
  "nina",
  "rue-cinderwhistle",
  "nettle-quickpocket",
  "tansy-tumbletoe",
  "dottie-ironmuffin",
  "vex-brimbuckle",
  "krug-fernhollow",
  "sister-marigold-sunbeam",
];
export const W = 58;
export const H = 58;
export const ROW = 2; // the first hero's square; the others stand on a diagonal from it
export const STEP = 5; // squares between two heroes, across and down: a close view sees no neighbour in line

const isKit = (item) => ["melee", "ranged"].includes(item?.stats?.kind) || item?.use === "shield";

function skinned(entry, catalog) {
  return { item: entry.item, skin: entry.skin || catalog.items[entry.item].skin };
}

export function kitOf(hero, catalog) {
  const all = [...Object.values(hero.holds || {}), ...(hero.inventory || [])];
  const seen = new Set();
  const out = [];
  for (const entry of all) {
    if (!isKit(catalog.items[entry.item])) continue;
    const held = skinned(entry, catalog);
    const key = `${held.item}|${held.skin}`;
    if (seen.has(key)) continue;
    seen.add(key);
    out.push(held);
  }
  return out;
}

function bothHands(catalog, item) {
  const props = catalog.items[item]?.stats?.props || [];
  return props.includes("two-handed");
}

function ownHolds(hero, catalog) {
  return Object.fromEntries(Object.entries(hero.holds || {}).map(([s, e]) => [s, skinned(e, catalog)]));
}

export function holdsWith(hero, catalog, held) {
  const own = ownHolds(hero, catalog);
  const full = skinned(held, catalog);
  const slot = catalog.skins[full.skin].hand || "right";
  const other = slot === "right" ? "left" : "right";
  const holds = { ...own, [slot]: full };
  const otherTwoHanded = holds[other] && bothHands(catalog, holds[other].item);
  if (bothHands(catalog, full.item) || otherTwoHanded) delete holds[other];
  return holds;
}

function figureOf(hero, catalog, cell, holds) {
  return {
    id: hero.id,
    name: hero.name,
    kind: "person",
    model: hero.model,
    zone: "dev",
    cell,
    facing: 180,
    side: "hero",
    hp: hero.hp,
    max_hp: hero.hp,
    holds,
    wears: {},
    status: "here",
  };
}

// only: {hero, item?, skin?} shows that hero alone (holding that item when given); null shows them all.
export function stateOf(catalog, heroes, only = null) {
  const shown = only ? heroes.filter((h) => h.id === only.hero) : heroes;
  if (only && !shown.length) throw new Error(`no hero "${only.hero}" on the weapons page`);
  const figures = shown.map((hero, i) => {
    const holds = only?.item
      ? holdsWith(hero, catalog, { item: only.item, skin: only.skin })
      : ownHolds(hero, catalog);
    return figureOf(hero, catalog, [ROW + i * STEP, ROW + i * STEP], holds);
  });
  return { v: 1, zone: "dev", figures, ground: [], fight: null };
}
