// Sneak on the page (docs/sight-and-sneak.md sections 2 and 5): outside a fight the action panel has a Sneak
// tile (the tip-toe icon, lit while on) that asks POST /api/sneak {seat, on} for the panel's hero, and a key
// (Z, in Settings > Keys) that presses it; a sneaking hero says "Sneaking" in the panel's marks and on its party
// card. In a fight the tile is not there.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { fakeStorage, fakeTarget, keyEvent, useStorage } from "./settings-fakes.mjs";
import { panelView } from "../../web/js/ui/panel-view.js";
import { makePanel } from "../../web/js/ui/panel.js";
import { makeAttackChoice } from "../../web/js/ui/attacks.js";
import { partyCards } from "../../web/js/ui/seats.js";
import { SNEAK_LINE, sneakItem } from "../../web/js/ui/sneak.js";
import { defaults, keyName } from "../../web/js/core/keymap.js";
import { keyAction } from "../../web/js/play/keys.js";
import { wireControls } from "../../web/js/play/controls.js";
import { iconOf } from "../../web/js/ui/icons.js";
import { UI_ICONS } from "../../web/js/ui/icon-names.js";

const staff = { id: "quarterstaff", name: "Quarterstaff", group: "weapon", cost: "action", kind: "melee" };

function snapshot({ fight = null, sneaking = false } = {}) {
  return {
    v: 3,
    seats: [
      { id: 1, hero: "roman", owner: "host", played_by: "host" },
      { id: 2, hero: "nina", owner: "sam", played_by: "sam" },
    ],
    figures: [
      { id: "roman", name: "Roman", side: "hero", hp: 9, max_hp: 9, ac: 12, attacks: [staff], sneaking },
      { id: "nina", name: "Nina", side: "hero", hp: 8, max_hp: 8, ac: 13, attacks: [] },
      { id: "gorp", name: "Gorp", side: "foe", hp: 5, max_hp: 5 },
    ],
    fight,
  };
}

const FIGHT = {
  round: 1,
  order: ["roman", "gorp"],
  at: 0,
  current: "roman",
  action_used: false,
  bonus_used: false,
  move_left: 6,
  speed: 6,
};

const viewOf = (state) => panelView({ latest: state, shown: state, meId: "host", seat: 1 });

beforeEach(() => useStorage(fakeStorage()));

// ---- what the panel shows (pure)

test("outside a fight the panel offers Sneak for its hero's seat, off until the snapshot says sneaking", () => {
  assert.deepEqual(viewOf(snapshot()).sneak, { seat: 1, on: false });
  assert.deepEqual(viewOf(snapshot({ sneaking: true })).sneak, { seat: 1, on: true });
});

test("a sneaking hero's panel marks say Sneaking", () => {
  assert.deepEqual(viewOf(snapshot({ sneaking: true })).hero.marks, [{ key: "sneaking", text: "Sneaking" }]);
  assert.deepEqual(viewOf(snapshot()).hero.marks, []);
});

test("in a fight there is no Sneak", () => {
  assert.equal(viewOf(snapshot({ fight: FIGHT })).sneak, null);
  const theirs = { ...FIGHT, at: 1, current: "gorp" };
  assert.equal(viewOf(snapshot({ fight: theirs })).sneak, null);
});

test("the party card of a sneaking hero says so", () => {
  const cards = partyCards(snapshot({ sneaking: true }), "host");
  const roman = cards.find((c) => c.id === "roman");
  const sneak = roman.marks.find((m) => m.kind === "sneak");
  assert.equal(sneak.short, "Sneaking");
  assert.match(sneak.title, /slow and quiet/);
  assert.equal(
    cards.find((c) => c.id === "nina").marks.some((m) => m.kind === "sneak"),
    false,
  );
});

test("the Sneak entry: a free toggle with the tip-toe icon, its key and what it does", () => {
  const off = sneakItem(false, "z");
  assert.equal(off.id, "sneak");
  assert.equal(off.name, "Sneak");
  assert.equal(off.cost, "free");
  assert.equal(iconOf(off).name, UI_ICONS.sneak);
  assert.match(off.about, /near half/);
  assert.match(off.about, /2 squares/);
  assert.match(off.note, /Click or press Z to sneak/);
  assert.match(sneakItem(true, "z").note, /Click or press Z to walk normally/);
  assert.match(sneakItem(false, null).note, /^Click to sneak/);
  assert.equal(SNEAK_LINE, "Sneaking: slow and quiet. A foe notices you only in the near half of its sight.");
});

// ---- the panel on screen

function panelWith() {
  installDom();
  const root = el();
  const asked = [];
  const tips = [];
  const panel = makePanel({
    root,
    choice: makeAttackChoice(),
    tip: { show: (item) => tips.push(item.id), hide: () => {} },
    onEndTurn: () => {},
    onSneak: (seat, on) => asked.push([seat, on]),
  });
  const sneakTile = () => root.querySelectorAll(".tile").find((t) => t.dataset.id === "sneak") || null;
  return { root, panel, asked, tips, sneakTile };
}

test("the Sneak tile shows outside a fight, lit while on; a click asks for the other way", () => {
  const { panel, asked, sneakTile, root } = panelWith();
  panel.render(viewOf(snapshot()));
  assert.ok(sneakTile(), "a Sneak tile");
  assert.ok(sneakTile().classList.contains("sneak"));
  assert.equal(sneakTile().classList.contains("on"), false);
  assert.equal(sneakTile().attributes["aria-pressed"], "false");
  assert.equal(root.querySelectorAll(".head")[0].textContent, "Common");
  sneakTile().click();
  panel.render(viewOf(snapshot({ sneaking: true })));
  assert.ok(sneakTile().classList.contains("on"));
  assert.equal(sneakTile().attributes["aria-pressed"], "true");
  assert.deepEqual(
    root.querySelectorAll(".mark").map((m) => m.textContent),
    ["Sneaking"],
  );
  sneakTile().click();
  assert.deepEqual(asked, [
    [1, true],
    [1, false],
  ]);
});

test("its card opens on hover like any tile's", () => {
  const { panel, tips, sneakTile } = panelWith();
  panel.render(viewOf(snapshot()));
  sneakTile().dispatch("pointerenter");
  assert.deepEqual(tips, ["sneak"]);
});

test("in a fight the Sneak tile is not there", () => {
  const { panel, sneakTile } = panelWith();
  panel.render(viewOf(snapshot({ fight: FIGHT })));
  assert.equal(sneakTile(), null);
});

// ---- the key

test("Sneak is on Z out of the box (C is the character sheet), named in Settings > Keys", () => {
  assert.equal(defaults().sneak, "z");
  assert.equal(defaults().sheet, "c");
  assert.equal(keyName(defaults().sneak), "Z");
});

test("Z sneaks, never while typing or on a key repeat", () => {
  const key = (extra = {}) => ({
    key: "z",
    repeat: false,
    ctrlKey: false,
    metaKey: false,
    altKey: false,
    ...extra,
  });
  assert.equal(keyAction(key(), { typing: false, boxEmpty: true }), "sneak");
  assert.equal(keyAction(key(), { typing: true, boxEmpty: true }), null);
  assert.equal(keyAction(key({ repeat: true }), { typing: false, boxEmpty: true }), null);
});

function wired(posted = []) {
  installDom();
  const target = fakeTarget();
  const bar = el("div");
  const tile = el("button", "tile sneak");
  const pressed = [];
  tile.addEventListener("click", () => pressed.push("sneak tile"));
  bar.append(tile);
  const controls = wireControls({
    states: { latest: null },
    composer: { boxEmpty: () => true, seat: () => 1 },
    mic: { start: () => {}, stop: () => {} },
    player: { skip: () => {} },
    timeline: { current: () => null },
    post: async (route, body) => {
      posted.push([route, body]);
      return { ok: true };
    },
    zoneExits: () => [],
    chosenAttack: () => null,
    target,
    turnbar: () => bar,
  });
  return { controls, target, bar, tile, pressed };
}

test("the key presses the panel's Sneak tile when it is there", () => {
  const { target, bar, tile, pressed } = wired();
  target.fire("keydown", keyEvent("z"));
  assert.deepEqual(pressed, ["sneak tile"]);
  tile.remove();
  target.fire("keydown", keyEvent("z"));
  bar.hidden = true;
  target.fire("keydown", keyEvent("z"));
  assert.deepEqual(pressed, ["sneak tile"]);
});

test("Sneak asks the server for the seat's hero", async () => {
  const posted = [];
  const { controls } = wired(posted);
  await controls.onSneak(1, true);
  assert.deepEqual(posted, [["sneak", { seat: 1, on: true }]]);
});
