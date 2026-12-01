// The attack bar's rules, pure (part of the action panel): the hero's entries from the snapshot (figure.attacks,
// docs/heroes.md section 2): attacks with a weapon, cantrips, spells with their level and the slots that can cast
// them, features with their uses left, the common moves; each needs the action or the bonus action. An entry is
// spent when nothing is left, or when what it costs is used this turn (fight.action_used, fight.bonus_used), or,
// for a spell with no free cast, when a spell slot was used this turn (fight.slotted: one slot a turn), or, outside
// a fight, when it is a common move that needs one (`calm: false`: "Only in a fight"). Nothing is chosen until the
// player chooses (docs/action-panel.md section 5.1): a click on a tile chooses it, a click on the chosen one lets
// go of it; then a click on a figure uses it (a foe, or a friend for a heal or a buff). One entry is chosen at a
// time. An entry aimed at the hero itself is used by its own click. A spell more than one slot level can cast takes
// the chosen level (the lowest at first). The screen never decides whether it works: the server answers the click.
//
//   GROUPS                                ["common", "weapon", "cantrip", "spell", "feature"], the bar's order
//   attackItems(figure, fight?, {calm}?) -> [{id, name, title, label, group, cost, level, aim, heals, left, free,
//                                    note, spent, why, calm, slots, shape, areas, kind, use, reach, range, roll,
//                                    school, to_hit, damage, type, save, math, about}]
//     title: what the tile, its card and the menus call it ("Dagger Stab"; the name when the snapshot has none);
//     calm: the server's `calm` of a common move (it works outside a fight), null for anything else; the option
//     calm: the hero is outside a fight; free: its casts with no slot left (0 for
//     none); to_hit .. about: the server's numbers and words for the panel's tooltip (docs/action-panel.md
//     section 2), null / "" / {} when the snapshot has none; the common moves (Dash, Dodge, ...) are group "common"
//     shape, areas: a cone or cube spell's {kind, size} and {"<foe id>": [[x, y]]} (docs/heroes.md section 8), else null
//     note: "Level 1 · 2 slots · 1 free" | "Level 2 · 1 free cast" | "1 use left" | "20 hit points left" | "";
//     why: "Action used" | "Bonus action used" | "None left" | "Only in a fight" | "";
//     slots: "free" (a cast with no slot left) and the slot levels that can cast it ([] for anything but a
//     levelled spell)
//   slotOfBody(item) -> level | null      the `slot` of the attack command: a chosen slot level when there was a choice
//   aimOf(item) -> "foe" | "friend" | "self"
//   chooseAttack(items, wanted) -> id | null      wanted when it is there, usable and aims at somebody, else none
//   makeAttackChoice() -> {pick(hero, id), toggle(hero, id) -> chosen?, letGo(), held() -> {hero, id} | null,
//                          pickSlot(hero, id, level), chosen(hero, items) -> item + {slot} | null, scope(key)}
//     chosen: asking for another hero, or for an entry that is spent or gone, lets go of it; scope(key): the moment
//     the choice belongs to (my turn of a round, outside a fight): a new key lets go of it

export const GROUPS = ["common", "weapon", "cantrip", "spell", "feature"];

const COSTS = { action: "action_used", bonus: "bonus_used" };
const USED = { action: "Action used", bonus: "Bonus action used" };

export function aimOf(item) {
  if (item.aim) return item.aim;
  return item.roll === "heal" || item.heals ? "friend" : "foe";
}

function groupOf(attack) {
  if (GROUPS.includes(attack.group)) return attack.group;
  if (attack.kind === "move") return "common";
  if (attack.kind !== "spell") return "weapon";
  return attack.level || attack.uses > 0 ? "spell" : "cantrip";
}

function plural(n, word) {
  return `${n} ${word}${n === 1 ? "" : "s"}`;
}

function hasNumber(n) {
  return n !== null && n !== undefined;
}

// A levelled spell: its level, the slots that can cast it and its casts with no slot (round 3: left = slots + free).
function spellNote(attack) {
  const level = `Level ${attack.level || 1}`;
  if (!hasNumber(attack.left)) return level;
  const free = attack.free || 0;
  const slots = attack.left - free;
  const words = [slots ? plural(slots, "slot") : "", free ? `${free} free` : ""].filter(Boolean);
  if (!words.length) return `${level} · none left`;
  if (!slots) return `${level} · ${plural(free, "free cast")}`;
  return `${level} · ${words.join(" · ")}`;
}

// A feature whose `left` is a pool of hit points, not uses (Lay on Hands: docs/notes/heroes.md round 2).
const POOLS = { "lay-on-hands": "hit point" };

function noteOf(attack, group) {
  const left = attack.left;
  if (group === "spell") return spellNote(attack);
  if (!hasNumber(left)) return "";
  return left ? `${plural(left, POOLS[attack.id] || "use")} left` : "none left";
}

function labelOf(attack) {
  if (attack.left === null || attack.left === undefined) return attack.name;
  return `${attack.name} (${attack.left ? `${attack.left} left` : "none left"})`;
}

// "action", "bonus", or "free" (Action Surge costs nothing of the turn).
function costOf(attack) {
  if (attack.cost === "free" || attack.cost === "bonus") return attack.cost;
  return attack.bonus === true ? "bonus" : "action";
}

const SLOTTED = "A spell slot was used this turn"; // the book: one spell slot a turn (fight.slotted)
const FIGHT_ONLY = "Only in a fight"; // a common move the server sends with `calm: false`, outside a fight

function whyOf(attack, cost, fight, group, calm) {
  if (calm && attack.calm === false) return FIGHT_ONLY;
  if (fight && COSTS[cost] && fight[COSTS[cost]]) return USED[cost];
  if (attack.left === 0) return "None left";
  if (group === "spell" && fight?.slotted && !(attack.free > 0)) return SLOTTED;
  return "";
}

// The ways to cast a levelled spell: "free" first when a cast with no slot is left (the server's default), then
// the slot levels that can cast it now (the server's `slots`; else its own level and up, with a slot left).
function slotLevels(figure, attack, group, fight) {
  if (group !== "spell") return [];
  const free = attack.free > 0 ? ["free"] : [];
  if (fight?.slotted) return free;
  if (Array.isArray(attack.slots)) return [...free, ...attack.slots];
  const casting = figure.sheet && figure.sheet.spellcasting;
  const slots = (casting && casting.slots) || [];
  const least = attack.level || 1;
  return [...free, ...slots.filter((s) => s.level >= least && s.left > 0).map((s) => s.level)];
}

// The slot level sent with the attack: only when the player had a choice and chose a slot (not the free cast).
export function slotOfBody(item) {
  const slots = item.slots || [];
  return slots.length > 1 && typeof item.slot === "number" ? item.slot : null;
}

// What the panel's tooltip says, as the server gives it (never worked out here); what an old snapshot lacks is none.
const NUMBERS = {
  kind: "",
  use: "",
  reach: 0,
  range: 0,
  roll: "",
  school: null,
  to_hit: null,
  damage: "",
  type: "",
  save: null,
  math: {},
  about: "",
};

function numbersOf(attack) {
  const out = {};
  for (const [key, none] of Object.entries(NUMBERS)) out[key] = attack[key] ?? none;
  return out;
}

function itemOf(figure, attack, fight, calm) {
  const group = groupOf(attack);
  const cost = costOf(attack);
  const why = whyOf(attack, cost, fight, group, calm);
  return {
    id: attack.id,
    name: attack.name,
    title: attack.title || attack.name,
    label: labelOf(attack),
    group,
    cost,
    level: attack.level || 0,
    aim: aimOf(attack),
    heals: attack.roll === "heal",
    left: attack.left ?? null,
    free: attack.free || 0,
    note: noteOf(attack, group),
    spent: Boolean(why),
    why,
    calm: attack.calm ?? null,
    slots: slotLevels(figure, attack, group, fight),
    shape: attack.shape || null,
    areas: attack.areas || null,
    ...numbersOf(attack),
  };
}

export function attackItems(figure, fight = null, { calm = false } = {}) {
  if (!figure || !figure.attacks) return [];
  return figure.attacks.map((attack) => itemOf(figure, attack, fight, calm));
}

export function chooseAttack(items, wanted) {
  const found = items.find((item) => item.id === wanted);
  return found && !found.spent && aimOf(found) !== "self" ? found.id : null;
}

function slotOf(item, kept) {
  const slots = item.slots || [];
  if (slots.includes(kept)) return kept;
  return slots.length ? slots[0] : null;
}

export function makeAttackChoice() {
  let held = null; // {hero, id}: the one chosen entry
  let moment = null; // the scope key the choice belongs to
  const levels = new Map(); // "hero:attack" -> slot level
  const letGo = () => (held = null);
  const pick = (hero, id) => (held = { hero, id });

  function chosen(hero, items) {
    if (!held) return null;
    const id = held.hero === hero ? chooseAttack(items, held.id) : null;
    if (id === null) return letGo();
    const item = items.find((one) => one.id === id);
    return { ...item, slot: slotOf(item, levels.get(`${hero}:${id}`)) };
  }

  return {
    pick,
    letGo,
    chosen,
    held: () => (held ? { ...held } : null),
    toggle(hero, id) {
      const same = Boolean(held && held.hero === hero && held.id === id);
      if (same) letGo();
      else pick(hero, id);
      return !same;
    },
    pickSlot: (hero, id, level) => levels.set(`${hero}:${id}`, level),
    scope(key) {
      if (key !== moment) letGo();
      moment = key;
    },
  };
}
