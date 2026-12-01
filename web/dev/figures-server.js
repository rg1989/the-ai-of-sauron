// The fake server of web/dev/figures.html: the cast of the first slice in a row on a plain ground, and the next
// snapshot of each cue (docs/contracts.md section 3).
//   W, H, ROW, CAST; stateOf(catalog, cast = CAST) -> the first snapshot
//   castOf(search) -> the rows of ?cast=<catalogue key>,<key>[&hold=<item>] (any figures: the name is the key's
//   last part, the side neutral, empty hands or that item in every right hand), or CAST without `cast`
//   makeNext(catalog) -> beatOf(s, cue, who, extra) -> the beat's fields; `s` (a copy) becomes the snapshot after it
//   extra: give {to, from: "stock", item}, drop {from: "pack", item} or {thrown: true, target} (a thrown weapon lands
//   on the target's square), walk {to}, attack {target, use}, hit {by, use, damage, crit}, miss {by, use},
//   heal {amount}, equip {slot, item}
//   level_up (a pillar of light, the figure grows for a moment), feature {to, name}

export const W = 30;
export const H = 14;
export const ROW = 6;
export const CAST = [
  ["roman", "Roman", "runaway-bestiary/roman", "hero", { right: { item: "quarterstaff" } }],
  ["nina", "Nina", "runaway-bestiary/nina", "hero", { right: { item: "dagger" } }],
  ["nib", "Nib", "runaway-bestiary/nib", "foe", { right: { item: "pie" }, left: { item: "pie" } }],
  ["gorp", "Gorp", "runaway-bestiary/gorp", "foe", { right: { item: "pie" } }],
  ["folio", "Folio", "runaway-bestiary/folio", "friend", {}],
  ["professor", "Professor Quillfeather", "runaway-bestiary/professor-barnaby-quillfeather", "neutral", {}],
  ["mayor", "Mayor Butterbun", "runaway-bestiary/mayor-hollyhock-butterbun", "neutral", {}],
  ["maple", "Maple", "runaway-bestiary/maple-crumbsworth", "neutral", { right: { item: "pie" } }],
  ["snikk", "Snikk", "runaway-bestiary/snikk", "neutral", {}],
  ["fizzwick", "Fizzwick", "runaway-bestiary/fizzwick", "foe", {}],
  ["nubbin", "Nubbin", "runaway-bestiary/nubbin", "foe", {}],
  ["kobold-1", "kobold", "creatures/kobold", "foe", { right: { item: "shortsword" } }],
  ["dottie", "Dottie", "runaway-bestiary/dottie-ironmuffin", "hero", { right: { item: "greatsword" } }],
  ["nettle", "Nettle", "runaway-bestiary/nettle-quickpocket", "hero", { right: { item: "shortsword" } }],
];

function holdsOf(catalog, holds) {
  const skinned = ([slot, h]) => [slot, { item: h.item, skin: h.skin || catalog.items[h.item].skin }];
  return Object.fromEntries(Object.entries(holds).map(skinned));
}

function figureOf(catalog, [id, name, model, side, holds], i) {
  const cell = [2 + i * 2, ROW];
  const looks = { holds: holdsOf(catalog, holds), wears: {}, status: "here" };
  return {
    id,
    name,
    kind: "person",
    model,
    zone: "dev",
    cell,
    facing: 180,
    side,
    hp: 7,
    max_hp: 7,
    ...looks,
  };
}

// A member of the fixed cast the catalogue does not know (the fixtures have no Dottie or Nettle) is left out.
const known = (catalog, [, , model, , holds]) =>
  Boolean(catalog.figures[model]) && Object.values(holds).every((h) => catalog.items[h.item]);

export function castOf(search) {
  const query = new URLSearchParams(search);
  const keys = (query.get("cast") || "")
    .split(",")
    .map((key) => key.trim())
    .filter(Boolean);
  if (!keys.length) return CAST;
  const hold = query.get("hold");
  const used = new Set();
  return keys.map((key) => {
    const name = key.split("/").pop();
    let id = name;
    for (let n = 2; used.has(id); n += 1) id = `${name}-${n}`;
    used.add(id);
    return [id, name, key, "neutral", hold ? { right: { item: hold } } : {}];
  });
}

// A figure named in the address must be there: a key or an item the catalogue lacks is an error (rule 2).
function mustKnow(catalog, [, , model, , holds]) {
  if (!catalog.figures[model]) throw new Error(`no figure ${model} in the catalogue`);
  for (const h of Object.values(holds)) {
    if (!catalog.items[h.item]) throw new Error(`no item ${h.item} in the catalogue`);
  }
}

export function stateOf(catalog, cast = CAST) {
  if (cast !== CAST) cast.forEach((who) => mustKnow(catalog, who));
  const figures = cast
    .map((who, i) => (known(catalog, who) ? figureOf(catalog, who, i) : null))
    .filter(Boolean);
  return { v: 1, zone: "dev", figures, ground: [], fight: null };
}

export const copy = (s) => JSON.parse(JSON.stringify(s));
export const fig = (s, id) => s.figures.find((f) => f.id === id);

function line(from, to) {
  const path = [];
  const [dx, dy] = [Math.sign(to[0] - from[0]), Math.sign(to[1] - from[1])];
  let [x, y] = from;
  while (x !== to[0] || y !== to[1]) {
    if (x !== to[0]) x += dx;
    else y += dy;
    path.push([x, y]);
  }
  return path;
}

function neighbour(s, id) {
  const me = fig(s, id);
  const others = s.figures.filter((f) => f.id !== id);
  others.sort((a, b) => Math.abs(a.cell[0] - me.cell[0]) - Math.abs(b.cell[0] - me.cell[0]));
  return others[0];
}

const freeHand = (f) => ["right", "left"].find((slot) => !f.holds[slot]) || null;
const heldHand = (f) => ["right", "left"].find((slot) => f.holds[slot]) || null;

// Each cue's next snapshot: k is {catalog, k.skinned(item), seq} of one page.
const NEXT = {
  walk(s, me, x) {
    const to = x.to || [me.cell[0], me.cell[1] + (me.cell[1] > ROW ? -3 : 3)];
    const path = line(me.cell, to);
    me.cell = to;
    return { path };
  },
  attack(s, me, x, k) {
    const target = x.target || neighbour(s, me.id).id;
    const held = me.holds.right || me.holds.left;
    return { target, use: x.use || (held ? k.catalog.items[held.item].use : "claws") };
  },
  hit(s, me, x) {
    const damage = x.damage ?? 2;
    me.hp = Math.max(1, me.hp - damage); // the dev page keeps everyone standing
    const crit = x.crit ? { crit: true } : {};
    return { by: x.by || neighbour(s, me.id).id, use: x.use || "staff", damage, ...crit };
  },
  // x.amount: the hp it gives back (default: up to full); a figure at 0 HP gets up
  heal(s, me, x) {
    const rose = me.hp === 0;
    const amount = Math.min(x.amount || me.max_hp, me.max_hp - me.hp);
    me.hp += amount;
    return { by: x.by || neighbour(s, me.id).id, amount, use: "spell", rose };
  },
  down(s, me) {
    me.hp = 0;
    return {};
  },
  // the fight's end: a downed figure comes round at 1 HP
  rise(s, me) {
    me.hp = Math.max(1, me.hp);
    return { amount: 1 };
  },
  join_party(s, me) {
    me.side = "friend";
    me.follows = "party";
    return { side: "friend" };
  },
  leave_party(s, me) {
    me.follows = null;
    return {};
  },
  miss: (s, me, x) => ({ by: x.by || neighbour(s, me.id).id, use: x.use || "staff" }),
  // x.from "pack": out of a hero's pack (x.item), the hands keep what they hold.
  drop(s, me, x, k) {
    if (x.thrown) return thrownDrop(s, me, x, k);
    const slot = x.from === "pack" ? null : heldHand(me);
    const held = slot ? me.holds[slot] : k.skinned(x.item || "pie");
    const g = { id: `g${++k.seq}`, ...held, zone: "dev", cell: [...me.cell] };
    if (slot) delete me.holds[slot];
    s.ground.push(g);
    return { item: g.id };
  },
  pick_up(s, me) {
    const g = s.ground.sort((a, b) => Math.abs(a.cell[0] - me.cell[0]) - Math.abs(b.cell[0] - me.cell[0]))[0];
    s.ground = s.ground.filter((x) => x !== g);
    const slot = freeHand(me);
    if (slot) me.holds[slot] = { item: g.item, skin: g.skin };
    return { item: g.id };
  },
  // x.from "stock": a person's stock (Maple's gooseberry pies, x.item), the hands keep what they hold.
  give(s, me, x, k) {
    const to = fig(s, x.to || neighbour(s, me.id).id);
    const slot = x.from === "stock" ? null : heldHand(me);
    const held = slot ? me.holds[slot] : k.skinned(x.item || "gooseberry-pie");
    if (slot) delete me.holds[slot];
    const into = freeHand(to);
    if (into) to.holds[into] = held;
    return { to: to.id, item: held.item };
  },
  // x.slot (default right) takes x.item (default a dagger); x.item null: the hand is stowed
  equip(s, me, x, k) {
    const slot = x.slot || "right";
    if (x.item === null) delete me.holds[slot];
    else me.holds[slot] = k.skinned(x.item || "dagger");
    return {};
  },
  // a level more: the figure's hit points grow (the card itself is the page's, not the board's)
  level_up(s, me) {
    me.max_hp = (me.max_hp || 8) + 6;
    me.hp = me.max_hp;
    return { level: 2, gains: ["Hit points +6"], picks: false };
  },
  // a class feature used on a figure (x.to, default the hero itself), x.name (default Bardic Inspiration)
  feature: (s, me, x) => ({ target: x.to || me.id, name: x.name || "Bardic Inspiration" }),
  flee(s, me) {
    const exit = [me.cell[0], H - 1];
    const path = line(me.cell, [me.cell[0], H - 2]);
    s.figures = s.figures.filter((f) => f !== me);
    return { path, exit };
  },
  burst(s, me, _x, k) {
    for (const slot of Object.keys(me.holds)) {
      s.ground.push({ id: `g${++k.seq}`, ...me.holds[slot], zone: "dev", cell: [...me.cell] });
    }
    s.figures = s.figures.filter((f) => f !== me);
    return {};
  },
  travel(s, me) {
    s.figures = s.figures.filter((f) => f !== me);
    return {};
  },
  emote: (s, me, x) => ({ emote: x.emote || "wave", seed: x.seed || 0 }),
  turn: () => ({}),
};

// A thrown weapon leaves the thrower's hand and lies on the target's square (game/rules/hand.py throw).
function thrownDrop(s, me, x, k) {
  const thrown = (h) => (k.catalog.items[h.item].stats?.props || []).includes("thrown");
  const slot = ["right", "left"].find((hand) => me.holds[hand] && thrown(me.holds[hand]));
  if (!slot) throw new Error(`${me.id} holds nothing it can throw`);
  const target = fig(s, x.target);
  const g = { id: `g${++k.seq}`, ...me.holds[slot], zone: "dev", cell: [...target.cell] };
  delete me.holds[slot];
  s.ground.push(g);
  return { item: g.id, thrown: true };
}

// A new kobold walks in from the south edge of the board to its square.
function spawnBeat(s, x, k) {
  const id = `kobold-${++k.seq + 1}`;
  const cell = x.cell || [1 + (k.seq % 6) * 4, ROW + 3];
  const snap = { ...figureOf(k.catalog, CAST[11], 0), id, cell, holds: {} };
  s.figures.push(snap);
  const edge = [cell[0], H - 1];
  return { who: id, path: [edge, ...line(edge, cell)] };
}

export function makeNext(catalog) {
  const k = { catalog, seq: 0, skinned: (item) => ({ item, skin: catalog.items[item].skin }) };
  return function beatOf(s, cue, who, extra = {}) {
    if (cue === "spawn") return spawnBeat(s, extra, k);
    const me = fig(s, who);
    if (!me && cue !== "turn") throw new Error(`${who} is not on the board`);
    return { who, ...NEXT[cue](s, me, extra, k) };
  };
}
