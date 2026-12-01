// The action panel on screen (docs/action-panel.md section 1): the hero at the left; on my turn what is left (the
// action disc, the bonus triangle, the squares, the slot diamonds) and a big End turn; every entry as an icon tile
// in its group, a spent one greyed; nothing is chosen until a tile is clicked, the chosen one is ringed and a
// second click lets go of it (section 5.1); a tile's card on hover, and what it would spend glows.
// End turn's own rules: tests/js/panel-end-turn.test.mjs; letting go and the calm Common group:
// tests/js/panel-choice.test.mjs.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { makePanel } from "../../web/js/ui/panel.js";
import { attackItems, makeAttackChoice } from "../../web/js/ui/attacks.js";

const fightNow = { action_used: false, bonus_used: false };
const entry = (id, name, group, extra = {}) => ({
  id,
  name,
  group,
  cost: "action",
  level: 0,
  left: null,
  ...extra,
});
const hero = (entries) => ({
  id: "roman",
  attacks: entries,
  sheet: {
    spellcasting: {
      slots: [
        { level: 1, max: 2, left: 2 },
        { level: 2, max: 1, left: 1 },
      ],
    },
  },
});
const ENTRIES = [
  entry("dodge", "Dodge", "common", { kind: "move", aim: "self" }),
  entry("quarterstaff", "quarterstaff", "weapon", {
    use: "staff",
    kind: "melee",
    title: "Quarterstaff Strike",
  }),
  entry("magic-missile", "Magic Missile", "spell", { level: 1, left: 3 }),
  entry("shield-of-faith", "Shield of Faith", "spell", { level: 1, left: 0, cost: "bonus", aim: "friend" }),
  entry("second-wind", "Second Wind", "feature", { cost: "bonus", aim: "self", left: 1 }),
];
const attacks = attackItems(hero(ENTRIES), fightNow);
const SLOTS = [
  { level: 1, max: 2, left: 1 },
  { level: 2, max: 1, left: 1 },
];

const mine = (extra = {}) => ({
  mode: "turn",
  mine: true,
  active: true,
  round: 1,
  current: "roman",
  title: "Your turn: Roman",
  hero: {
    id: "roman",
    name: "Roman",
    portrait: "/art/portraits/runaway-bestiary/roman.jpg",
    hp: 7,
    max_hp: 9,
    ac: 12,
    marks: [{ key: "dodging", text: "Dodging" }],
  },
  economy: { action: "ready", bonus: "ready", moves: 4, speed: 6, slots: SLOTS },
  attacks,
  slots: SLOTS,
  dash: null,
  endTurn: { seat: 1 },
  ...extra,
});
const theirs = () => ({
  ...mine(),
  mode: "wait",
  mine: false,
  active: false,
  title: "Gorp's turn",
  economy: null,
  endTurn: null,
});
const calm = () => ({
  ...mine(),
  mode: "calm",
  mine: false,
  title: "",
  economy: null,
  endTurn: null,
  attacks: attacks.filter((a) => a.group !== "common"),
});

let bar;
let ended;
let used;
let heroes;
let shown;
let choice;
let panel;

beforeEach(() => {
  installDom();
  bar = el();
  ended = [];
  used = [];
  heroes = [];
  shown = [];
  choice = makeAttackChoice();
  const tip = { show: (item, node, options) => shown.push([item.id, options]), hide: () => shown.push(null) };
  panel = makePanel({
    root: bar,
    choice,
    tip,
    onEndTurn: (seat) => ended.push(seat),
    onUse: (seat, item) => used.push([seat, item.id]),
    onHero: (id) => heroes.push(id),
  });
});

const endButton = () => bar.querySelector(".end");
const tiles = () => bar.querySelectorAll(".tile");
const tile = (id) => tiles().find((t) => t.dataset.id === id);
const chosenIds = () =>
  tiles()
    .filter((t) => t.classList.contains("chosen"))
    .map((t) => t.dataset.id);
const heads = () => bar.querySelectorAll(".head").map((h) => h.textContent);

test("no view (a watcher): the panel hides", () => {
  panel.render(null);
  assert.equal(bar.hidden, true);
});

test("on my turn: the hero with health, AC and marks, what is left, and an enabled End turn", () => {
  panel.render(mine());
  assert.equal(bar.hidden, false);
  assert.ok(bar.classList.contains("mine"));
  assert.equal(bar.querySelector(".hero-name").textContent, "Roman");
  assert.equal(bar.querySelector(".hp-text").textContent, "7 / 9");
  assert.equal(bar.querySelector(".ac").textContent, "AC 12");
  assert.deepEqual(
    bar.querySelectorAll(".mark").map((m) => m.textContent),
    ["Dodging"],
  );
  assert.equal(bar.querySelector(".econ").hidden, false);
  assert.match(bar.querySelector(".moves-text").textContent, /4 \/ 6/);
  assert.equal(endButton().hidden, false);
  assert.ok(!endButton().disabled);
  endButton().click();
  assert.deepEqual(ended, [1]);
});

test("the action disc and the bonus triangle go hollow once used; a spent slot's diamond is hollow", () => {
  panel.render(mine({ economy: { action: "used", bonus: "ready", moves: 0, speed: 6, slots: SLOTS } }));
  assert.ok(bar.querySelector(".disc").classList.contains("used"));
  assert.ok(!bar.querySelector(".tri").classList.contains("used"));
  const diamonds = bar.querySelectorAll(".dia");
  assert.deepEqual(
    diamonds.map((d) => d.classList.contains("spent")),
    [false, true, false],
  );
  assert.equal(endButton().hidden, false);
});

test("every entry is a tile in its group: Common, Attacks, the spell levels with their slots, Features", () => {
  panel.render(mine());
  assert.deepEqual(heads(), ["Common", "Attacks", "Level 1", "Features"]);
  assert.deepEqual(
    tiles().map((t) => t.dataset.id),
    ["dodge", "quarterstaff", "magic-missile", "shield-of-faith", "second-wind"],
  );
  assert.ok(tile("shield-of-faith").classList.contains("spent"));
  assert.ok(tile("shield-of-faith").querySelector(".c-bonus"));
  assert.ok(tile("quarterstaff").querySelector(".c-action"));
  assert.equal(tile("magic-missile").querySelector(".badge").textContent, "3");
  assert.equal(tile("quarterstaff").querySelector(".badge"), null);
  assert.equal(
    tile("quarterstaff").querySelector(".glyph").style["--icon"],
    'url("/icons/gi/wizard-staff.svg")',
  );
  assert.equal(tile("quarterstaff").attributes["aria-label"], "Quarterstaff Strike"); // the attack's title
  assert.deepEqual(chosenIds(), []); // nothing is chosen until the player chooses
});

test("a click on a tile chooses it, a click on another chooses that one; the choice outlives a new state", () => {
  panel.render(mine());
  tile("magic-missile").click();
  assert.deepEqual(chosenIds(), ["magic-missile"]);
  assert.equal(choice.chosen("roman", attacks).id, "magic-missile");
  panel.render(mine({ economy: { action: "ready", bonus: "ready", moves: 3, speed: 6, slots: SLOTS } }));
  assert.deepEqual(chosenIds(), ["magic-missile"]);
  tile("quarterstaff").click();
  assert.deepEqual(chosenIds(), ["quarterstaff"]);
});

test("a spent tile cannot be chosen", () => {
  panel.render(mine());
  tile("shield-of-faith").click();
  assert.deepEqual(chosenIds(), []);
});

test("the chosen spell that two slot levels can cast offers the levels under its group, and a click takes one", () => {
  panel.render(mine());
  assert.equal(bar.querySelector(".lvl"), null);
  tile("magic-missile").click();
  const levels = bar.querySelectorAll(".lvl");
  assert.deepEqual(
    levels.map((b) => b.textContent),
    ["1st", "2nd"],
  );
  assert.ok(levels[0].classList.contains("chosen"));
  levels[1].click();
  assert.equal(choice.chosen("roman", attacks).slot, 2);
  assert.ok(bar.querySelectorAll(".lvl")[1].classList.contains("chosen"));
});

test("an entry aimed at the hero itself is used by its own click, never chosen", () => {
  panel.render(mine());
  tile("second-wind").click();
  tile("dodge").click();
  assert.deepEqual(used, [
    [1, "second-wind"],
    [1, "dodge"],
  ]);
  assert.deepEqual(chosenIds(), []);
});

test("hovering a tile opens its card and lights what it would spend; leaving puts both away", () => {
  panel.render(mine());
  tile("quarterstaff").dispatch("pointerenter");
  assert.equal(shown.at(-1)[0], "quarterstaff");
  assert.ok(bar.querySelector(".disc").classList.contains("glow"));
  assert.ok(!bar.querySelector(".tri").classList.contains("glow"));
  tile("quarterstaff").dispatch("pointerleave");
  assert.equal(shown.at(-1), null);
  assert.ok(!bar.querySelector(".disc").classList.contains("glow"));
  tile("magic-missile").dispatch("pointerenter");
  const lit = bar.querySelectorAll(".dia").filter((d) => d.classList.contains("glow"));
  assert.equal(lit.length, 1);
  assert.equal(lit[0].dataset.level, "1");
});

test("on another's turn: my hero dimmed, whose turn over the tiles, no End turn, tiles do nothing, cards still open", () => {
  panel.render(theirs());
  assert.ok(bar.classList.contains("theirs"));
  assert.equal(bar.querySelector(".over").textContent, "Gorp's turn");
  assert.equal(bar.querySelector(".over").hidden, false);
  assert.equal(endButton().hidden, true);
  assert.equal(bar.querySelector(".econ").hidden, true);
  tile("magic-missile").click();
  tile("second-wind").click();
  assert.deepEqual(chosenIds(), []); // nothing is ringed: a click on a figure uses nothing now
  assert.equal(choice.chosen("roman", attacks), null);
  assert.deepEqual(used, []);
  tile("magic-missile").dispatch("pointerenter");
  assert.equal(shown.at(-1)[0], "magic-missile");
  assert.equal(shown.at(-1)[1].waiting, "Gorp's turn");
  assert.equal(shown.at(-1)[1].above, bar); // the card stays above the panel
});

test("outside a fight: calm, no economy, no End turn; a tile still chooses", () => {
  panel.render(calm());
  assert.ok(bar.classList.contains("calm"));
  assert.equal(bar.querySelector(".econ").hidden, true);
  assert.equal(endButton().hidden, true);
  assert.equal(bar.querySelector(".over").hidden, true);
  tile("magic-missile").click();
  assert.deepEqual(chosenIds(), ["magic-missile"]);
});

test("a click on the portrait opens the hero's sheet", () => {
  panel.render(mine());
  bar.querySelector(".hero").click();
  assert.deepEqual(heroes, ["roman"]);
});

test("a rogue's walk-past-the-movement Dash shows as a note tile among the features until the server sends moves", () => {
  panel.render(mine({ dash: { squares: 6, spent: false } }));
  const note = bar.querySelector(".info");
  assert.ok(note);
  assert.equal(note.dataset.id, "cunning-action");
  note.click();
  assert.deepEqual(used, []);
});

// Owner, 2026-11-22: the hero's portrait, health, AC and movement in a card of its own at the bottom left, mirroring
// the minimap; the bar holds only the actions.
test("with a hero card the hero sits there, with its movement on my turn, and the card follows the bar", () => {
  const card = el();
  const own = el();
  const panelled = makePanel({
    root: own,
    heroRoot: card,
    choice,
    tip: { show() {}, hide() {} },
    onEndTurn() {},
  });
  panelled.render(mine());
  assert.equal(own.querySelector(".hero"), null, "no hero in the bar");
  assert.equal(card.querySelector(".hero-name").textContent, "Roman");
  assert.match(card.querySelector(".hero-moves").textContent, /4 \/ 6/);
  assert.ok(card.classList.contains("mine"));
  panelled.render(calm());
  assert.equal(card.querySelector(".hero-moves").hidden, true, "outside a fight no movement line");
  panelled.render(null);
  assert.equal(card.hidden, true);
});
