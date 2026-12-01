// The rows of the right click's menu on the page (web/js/ui/menu-tile-rows.js, docs/action-panel.md section 5.2):
// a weapon attack's tile, a spell's (with the slot levels as rows when there is a choice), a feature's or a common
// move's, the Sneak tile, and a spell in the spellbook.
import { test } from "node:test";
import assert from "node:assert/strict";
import { tileMenuOf } from "../../web/js/ui/menu-tile-rows.js";
import { panelView } from "../../web/js/ui/panel-view.js";

const entry = (id, title, group, more = {}) => ({
  id,
  name: title.toLowerCase(),
  title,
  group,
  cost: "action",
  aim: "foe",
  left: null,
  ...more,
});
const book = (id, name, level) => ({
  id,
  name,
  level,
  school: "Evocation",
  cost: "action",
  text: `${name}.`,
});

function snapshot(extra = {}) {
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
        attacks: [
          entry("dagger", "Dagger Stab", "weapon", { kind: "melee", use: "dagger" }),
          entry("fire-bolt", "Fire Bolt", "cantrip", { kind: "spell" }),
          entry("magic-missile", "Magic Missile", "spell", { level: 1, left: 3, slots: [1, 2], free: 1 }),
          entry("ice-knife", "Ice Knife", "spell", { level: 1, left: 0, slots: [] }),
          entry("false-life", "False Life", "spell", { level: 1, left: 2, slots: [1], aim: "self" }),
          entry("second-wind", "Second Wind", "feature", { aim: "self", cost: "bonus", left: 1 }),
          entry("dash", "Dash", "common", { kind: "move", aim: "self", calm: false }),
          entry("shove", "Shove", "common", { kind: "move", calm: true }),
        ],
        sheet: {
          spellcasting: {
            ability: "int",
            dc: 13,
            attack: 5,
            slots: [
              { level: 1, max: 2, left: 2 },
              { level: 2, max: 1, left: 1 },
            ],
            cantrips: [book("fire-bolt", "Fire Bolt", 0)],
            prepared: [
              book("magic-missile", "Magic Missile", 1),
              book("ice-knife", "Ice Knife", 1),
              book("false-life", "False Life", 1),
            ],
            known: [book("shatter", "Shatter", 2)],
            changes: "long",
          },
        },
      },
      { id: "nina", name: "Nina", side: "hero", attacks: [], sheet: {} },
      { id: "gorp", name: "Gorp", side: "foe" },
    ],
    fight: null,
    floor: { open: true },
    ...extra,
  };
}

const FIGHT = { round: 1, order: ["roman", "gorp"], at: 0, current: "roman", move_left: 6, speed: 6 };

function menu(target, state = snapshot(), meId = "host") {
  const view = panelView({ latest: state, meId, seat: 1 });
  return tileMenuOf(target, { state, meId, view });
}
const labels = (shown) => shown.rows.map((row) => row.label);
const tile = (id) => ({ kind: "tile", id });

test("a weapon attack's tile: Use (it chooses the tile), Open inventory", () => {
  const shown = menu(tile("dagger"));
  assert.equal(shown.head, "Dagger Stab");
  assert.deepEqual(labels(shown), ["Use", "Open inventory"]);
  assert.deepEqual(shown.rows[0].do, { choose: { hero: "roman", id: "dagger" } });
  assert.equal(shown.rows[0].icon, "plain-dagger");
  assert.deepEqual(shown.rows[1].do, { open: { hero: "roman", view: "inventory" } });
});

test("a spell's tile: Cast, Open spellbook; with several ways to cast it, each is a row", () => {
  const bolt = menu(tile("fire-bolt"));
  assert.deepEqual(labels(bolt), ["Cast", "Open spellbook"]);
  assert.deepEqual(bolt.rows[0].do, { choose: { hero: "roman", id: "fire-bolt" } });
  assert.deepEqual(bolt.rows[1].do, { open: { hero: "roman", view: "spellbook" } });
  const missile = menu(tile("magic-missile"));
  assert.equal(missile.head, "Magic Missile");
  assert.deepEqual(labels(missile), [
    "Cast · free cast",
    "Cast · 1st-level slot",
    "Cast · 2nd-level slot",
    "Open spellbook",
  ]);
  assert.deepEqual(missile.rows[0].do, { choose: { hero: "roman", id: "magic-missile", slot: "free" } });
  assert.deepEqual(missile.rows[2].do, { choose: { hero: "roman", id: "magic-missile", slot: 2 } });
});

test("a spell aimed at the hero itself is cast by its row, as its tile's click casts it", () => {
  const shown = menu(tile("false-life"));
  assert.deepEqual(labels(shown), ["Cast", "Open spellbook"]);
  assert.deepEqual(shown.rows[0].do, { use: { seat: 1, attack: "false-life" } });
});

test("a feature's or a common move's tile: Use, Character sheet", () => {
  const wind = menu(tile("second-wind"));
  assert.deepEqual(labels(wind), ["Use", "Character sheet"]);
  assert.deepEqual(wind.rows[0].do, { use: { seat: 1, attack: "second-wind" } });
  assert.deepEqual(wind.rows[1].do, { open: { hero: "roman", view: "sheet" } });
  const shove = menu(tile("shove"));
  assert.deepEqual(labels(shove), ["Use", "Character sheet"]);
  assert.deepEqual(shove.rows[0].do, { choose: { hero: "roman", id: "shove" } });
});

test("a spent entry's row is dim with its reason; the window row still works", () => {
  const dash = menu(tile("dash"));
  assert.deepEqual([dash.rows[0].dim, dash.rows[0].why], [true, "Only in a fight"]);
  assert.equal(dash.rows[1].dim, undefined);
  const knife = menu(tile("ice-knife"));
  assert.deepEqual([knife.rows[0].label, knife.rows[0].dim, knife.rows[0].why], ["Cast", true, "None left"]);
  const used = menu(tile("dagger"), snapshot({ fight: { ...FIGHT, action_used: true } }));
  assert.deepEqual([used.rows[0].dim, used.rows[0].why], [true, "Action used"]);
});

test("on another's turn the Use row is dim with whose turn it is", () => {
  const theirs = menu(tile("dagger"), snapshot({ fight: { ...FIGHT, at: 1, current: "gorp" } }));
  assert.deepEqual([theirs.rows[0].dim, theirs.rows[0].why], [true, "Gorp's turn"]);
  assert.equal(theirs.rows[1].dim, undefined);
});

test("the Sneak tile: Sneak or Walk normally, Character sheet; none in a fight", () => {
  const off = menu({ kind: "sneak" });
  assert.equal(off.head, "Sneak");
  assert.deepEqual(labels(off), ["Sneak", "Character sheet"]);
  assert.deepEqual(off.rows[0].do, { sneak: { seat: 1, on: true } });
  const state = snapshot();
  state.figures[0].sneaking = true;
  const on = menu({ kind: "sneak" }, state);
  assert.deepEqual(labels(on), ["Walk normally", "Character sheet"]);
  assert.deepEqual(on.rows[0].do, { sneak: { seat: 1, on: false } });
  assert.equal(menu({ kind: "sneak" }, snapshot({ fight: FIGHT })), null);
});

test("a tile that is gone, or a watcher: no menu", () => {
  assert.equal(menu(tile("gone")), null);
  assert.equal(menu(tile("dagger"), snapshot(), "watcher"), null);
});

const inBook = (id, hero = "roman") => ({ kind: "spell", hero, id });

test("a spell in the spellbook: Cast does what its click does; several slot levels are rows", () => {
  const bolt = menu(inBook("fire-bolt"));
  assert.equal(bolt.head, "Fire Bolt");
  assert.deepEqual(labels(bolt), ["Cast", "Character sheet"]);
  assert.deepEqual(bolt.rows[0].do, { press: { hero: "roman", id: "fire-bolt" } });
  const missile = menu(inBook("magic-missile"));
  assert.deepEqual(labels(missile), [
    "Cast · free cast",
    "Cast · 1st-level slot",
    "Cast · 2nd-level slot",
    "Character sheet",
  ]);
  assert.deepEqual(missile.rows[1].do, { press: { hero: "roman", id: "magic-missile", slot: 1 } });
});

test("a spell in the book that cannot be cast now is a dim row with why; so is one in another player's book", () => {
  const knife = menu(inBook("ice-knife"));
  assert.deepEqual([knife.rows[0].dim, knife.rows[0].why], [true, "None left"]);
  const later = menu(inBook("shatter"));
  assert.deepEqual([later.rows[0].dim, later.rows[0].why], [true, "Not prepared"]);
  const theirs = menu(inBook("fire-bolt"), snapshot(), "sam");
  assert.deepEqual([theirs.rows[0].dim, theirs.rows[0].why], [true, "Not your hero"]);
  assert.equal(menu(inBook("no-such-spell")), null);
  const watcher = menu(inBook("fire-bolt"), snapshot(), "watcher");
  assert.deepEqual([watcher.rows[0].dim, watcher.rows[0].why], [true, "Not your hero"]);
});
