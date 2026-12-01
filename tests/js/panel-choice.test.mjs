// The action panel's chosen tile and its Common group outside a fight (docs/action-panel.md sections 5.1 and 5.5):
// a click on the chosen tile lets go of it; the choice is let go when my turn ends, and one let go elsewhere (a
// right click, Esc, a use) shows at the next render; outside a fight one Common group holds Sneak, Shove and the
// moves that need a fight, dim.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { makePanel } from "../../web/js/ui/panel.js";
import { attackItems, makeAttackChoice } from "../../web/js/ui/attacks.js";

const entry = (id, name, group, extra = {}) => ({
  id,
  name,
  group,
  cost: "action",
  level: 0,
  left: null,
  ...extra,
});
const ENTRIES = [
  entry("quarterstaff", "quarterstaff", "weapon", { use: "staff", kind: "melee" }),
  entry("magic-missile", "Magic Missile", "spell", { level: 1, left: 3 }),
  entry("second-wind", "Second Wind", "feature", { cost: "bonus", aim: "self", left: 1 }),
  entry("shove", "Shove", "common", { kind: "move", aim: "foe", calm: true }),
  entry("dash", "Dash", "common", { kind: "move", aim: "self", calm: false }),
];
const roman = {
  id: "roman",
  attacks: ENTRIES,
  sheet: { spellcasting: { slots: [{ level: 1, max: 2, left: 2 }] } },
};
const attacks = attackItems(roman, { action_used: false, bonus_used: false });
const HERO = { id: "roman", name: "Roman", portrait: "/roman.jpg", hp: 7, max_hp: 9, ac: 12, marks: [] };

const mine = (extra = {}) => ({
  mode: "turn",
  mine: true,
  active: true,
  round: 1,
  current: "roman",
  seat: 1,
  title: "Your turn: Roman",
  hero: HERO,
  economy: { action: "ready", bonus: "ready", moves: 4, speed: 6, slots: [] },
  attacks,
  slots: [],
  dash: null,
  endTurn: { seat: 1 },
  sneak: null,
  ...extra,
});
const theirs = () =>
  mine({ mode: "wait", mine: false, active: false, title: "Gorp's turn", economy: null, endTurn: null });
const calm = (extra = {}) =>
  mine({
    mode: "calm",
    mine: false,
    round: null,
    title: "",
    economy: null,
    endTurn: null,
    attacks: attackItems(roman, null, { calm: true }),
    sneak: { seat: 1, on: false },
    ...extra,
  });

let bar;
let used;
let sneaked;
let choice;
let panel;

beforeEach(() => {
  installDom();
  bar = el();
  used = [];
  sneaked = [];
  choice = makeAttackChoice();
  panel = makePanel({
    root: bar,
    choice,
    tip: { show: () => {}, hide: () => {} },
    onEndTurn: () => {},
    onUse: (seat, item) => used.push([seat, item.id]),
    onSneak: (seat, on) => sneaked.push([seat, on]),
  });
});

const tiles = () => bar.querySelectorAll(".tile");
const tile = (id) => tiles().find((t) => t.dataset.id === id);
const chosenIds = () =>
  tiles()
    .filter((t) => t.classList.contains("chosen"))
    .map((t) => t.dataset.id);
const heads = () => bar.querySelectorAll(".head").map((h) => h.textContent);

test("a click on the chosen tile lets go of it", () => {
  panel.render(mine());
  tile("magic-missile").click();
  tile("magic-missile").click();
  assert.deepEqual(chosenIds(), []);
  assert.equal(choice.chosen("roman", attacks), null);
});

test("the choice is let go when my turn ends, and a choice let go elsewhere shows at the next render", () => {
  panel.render(mine());
  tile("magic-missile").click();
  panel.render(theirs());
  panel.render(mine({ round: 2 }));
  assert.deepEqual(chosenIds(), []);
  tile("quarterstaff").click();
  choice.letGo(); // a right click, Esc, a use (play/right-click.js, play/controls.js)
  panel.render(mine({ round: 2 }));
  assert.deepEqual(chosenIds(), []);
});

// docs/action-panel.md section 5.5: the page outside a fight: the Common group holds Sneak, Shove, then the dim ones.
test("outside a fight one Common group holds Sneak, Shove and the moves that need a fight, dim", () => {
  panel.render(calm());
  assert.deepEqual(heads(), ["Common", "Attacks", "Level 1", "Features"]);
  const common = bar.querySelector(".grp-common").querySelectorAll(".tile");
  assert.deepEqual(
    common.map((t) => t.dataset.id),
    ["sneak", "shove", "dash"],
  );
  assert.ok(tile("dash").classList.contains("spent"));
  assert.ok(!tile("shove").classList.contains("spent"));
  tile("dash").click();
  assert.deepEqual(used, []); // a dim tile does nothing
  tile("shove").click();
  assert.deepEqual(chosenIds(), ["shove"]);
  tile("sneak").click();
  assert.deepEqual(sneaked, [[1, true]]);
});

test("a hero with no common move outside a fight (an old snapshot) still has Sneak under Common", () => {
  const view = calm();
  panel.render({ ...view, attacks: view.attacks.filter((a) => a.group !== "common") });
  assert.deepEqual(heads(), ["Common", "Attacks", "Level 1", "Features"]);
  assert.deepEqual(
    bar
      .querySelector(".grp-common")
      .querySelectorAll(".tile")
      .map((t) => t.dataset.id),
    ["sneak"],
  );
});

test("outside a fight an entry aimed at the hero itself is used with the seat the panel shows", () => {
  panel.render(calm());
  tile("second-wind").click();
  assert.deepEqual(used, [[1, "second-wind"]]);
});

test("a panel put away (a New game's lobby) lets go of the choice: the new game starts with nothing chosen", () => {
  panel.render(calm());
  tile("magic-missile").click();
  panel.render(null);
  panel.render(calm());
  assert.deepEqual(chosenIds(), []);
  assert.equal(choice.held(), null);
});
