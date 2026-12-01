// The snapshot of the right click's menu tests (tests/js/menu-rows.test.mjs, menu-rows-things.test.mjs): Roman (mine,
// a wizard with attacks, spells and the common moves), Nina (another player's hero), Folio (a friend of the party),
// Maple (a person), Nib (a foe), a pie on the ground; and `menu(target, state?, meId?)`: its rows on my screen;
// `row(shown, label)` finds a row in the menu or in a group's submenu, `inside(shown, group)` lists a submenu.
import { menuOf } from "../../web/js/ui/menu-rows.js";
import { panelView } from "../../web/js/ui/panel-view.js";

export const weapon = (id, name, title, more = {}) => ({
  id,
  name,
  title,
  group: "weapon",
  kind: "melee",
  cost: "action",
  aim: "foe",
  use: "dagger",
  left: null,
  ...more,
});
export const spell = (id, title, more = {}) => ({
  id,
  name: title.toLowerCase(),
  title,
  group: "spell",
  kind: "spell",
  cost: "action",
  level: 1,
  aim: "foe",
  left: 2,
  slots: [1],
  free: 0,
  ...more,
});
export const feature = (id, title, aim, more = {}) => ({
  id,
  name: title,
  title,
  group: "feature",
  kind: "feature",
  cost: "action",
  aim,
  left: 1,
  ...more,
});
const move = (id, title, aim, calm) => ({
  id,
  name: title,
  title,
  group: "common",
  kind: "move",
  cost: "action",
  aim,
  calm,
  left: null,
});

const ROMAN = [
  weapon("quarterstaff", "quarterstaff", "Quarterstaff Strike", { use: "staff" }),
  weapon("dagger", "dagger", "Dagger Stab"),
  weapon("dagger-thrown", "thrown dagger", "Throw Dagger", { kind: "ranged", use: "thrown" }),
  spell("fire-bolt", "Fire Bolt", { group: "cantrip", level: 0, left: null, slots: null }),
  spell("magic-missile", "Magic Missile", { slots: [1, 2] }),
  spell("mage-armor", "Mage Armor", { aim: "friend", roll: "buff" }),
  spell("false-life", "False Life", { aim: "self", roll: "buff" }),
  weapon("unarmed-strike", "unarmed strike", "Punch", { use: "unarmed" }),
  move("dash", "Dash", "self", false),
  move("help", "Help", "foe", false),
  move("shove", "Shove", "foe", true),
];

export function snapshot(extra = {}) {
  return {
    phase: "play",
    seats: [
      { id: 1, hero: "roman", owner: "host", owner_name: "Roman", played_by: "host" },
      { id: 2, hero: "nina", owner: "sam", owner_name: "Sam", played_by: "sam" },
    ],
    figures: [
      {
        id: "roman",
        name: "Roman",
        side: "hero",
        cell: [8, 10],
        hp: 9,
        max_hp: 9,
        attacks: ROMAN,
        sheet: { spellcasting: { slots: [{ level: 1, max: 2, left: 2 }] } },
      },
      { id: "nina", name: "Nina", side: "hero", cell: [9, 10], hp: 8, max_hp: 8, attacks: [], sheet: {} },
      { id: "folio", name: "Folio", side: "friend", cell: [7, 9] },
      { id: "maple", name: "Maple", side: "neutral", cell: [14, 20] },
      { id: "nib", name: "Nib", side: "foe", cell: [9, 11] },
    ],
    ground: [{ id: "g1", item: "pie", cell: [9, 12] }],
    fight: null,
    floor: { open: true },
    map: { zone: "thimblewick" },
    ...extra,
  };
}

export const FIGHT = {
  round: 1,
  order: ["roman", "nib", "nina"],
  at: 0,
  current: "roman",
  move_left: 6,
  speed: 6,
};
const EXITS = [{ cell: [9, 25], to: "The Underburrow (down the old well)", zone: "underburrow" }];

export function menu(target, state = snapshot(), meId = "host") {
  const view = panelView({ latest: state, meId, seat: 1 });
  return menuOf(target, { state, meId, view, exits: EXITS });
}
export const labels = (shown) => shown.rows.map((one) => one.label);

// A row by its label: of the menu itself, else of one of its groups' submenus.
export function row(shown, label) {
  const top = shown.rows.find((one) => one.label === label);
  if (top) return top;
  const nested = shown.rows.flatMap((one) => one.rows || []);
  return nested.find((one) => one.label === label);
}

// What a group's submenu holds: its rows' labels, a small head as "# Cantrips".
export function inside(shown, group) {
  const found = shown.rows.find((one) => one.label === group);
  return found && found.rows ? found.rows.map((one) => (one.head ? `# ${one.head}` : one.label)) : null;
}

export const fig = (id) => ({ kind: "figure", id });
