// The spellbook window (docs/action-panel.md section 5.3) on the hero fixtures: K opens it for a caster, as do the
// head's third button and the sheet's "Open spellbook"; a hero with no spells has no button and K says so as a
// toast; every spell is a tile with its name in its shelf; for the hero's own player a click chooses the entry for
// the panel (onChoose) or casts one aimed at the hero itself (onUse, the window closes); anyone else's is read only.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { fakeStorage, fakeTarget, keyEvent, useStorage } from "./settings-fakes.mjs";
import { makeHeroWindows } from "../../web/js/ui/heroes/hero-window.js";
import { makeBookHooks } from "../../web/js/ui/heroes/book-hooks.js";
import { makeAttackChoice } from "../../web/js/ui/attacks.js";
import { ME, heroState } from "../../web/dev/fixtures/heroes.js";

const entry = (id, group, aim, roll, more = {}) => ({
  id,
  name: id.replace("-", " "),
  group,
  kind: "spell",
  cost: "action",
  level: group === "cantrip" ? 0 : 1,
  aim,
  roll,
  left: group === "cantrip" ? null : 1,
  slots: group === "cantrip" ? [] : [1],
  ...more,
});

let w;
let root;
let target;
let state;
let toasts;
let chosen;
let used;

function windows() {
  root = el();
  target = fakeTarget();
  state = heroState();
  const roman = state.figures.find((f) => f.id === "roman");
  roman.attacks = [
    entry("fire-bolt", "cantrip", "foe", "attack", { to_hit: 5, damage: "1d10", type: "fire" }),
    entry("ray-of-frost", "cantrip", "foe", "attack"),
    entry("magic-missile", "spell", "foe", "auto"),
    entry("mage-armor", "spell", "self", "buff"),
    entry("thunderwave", "spell", "foe", "save"),
  ];
  toasts = [];
  chosen = [];
  used = [];
  w = makeHeroWindows({
    root,
    latest: () => state,
    meId: () => ME,
    post: async () => ({ ok: true }),
    toast: (text) => toasts.push(text),
    portraitOf: (id) => `/art/portraits/runaway-bestiary/${id}.jpg`,
    canOpen: () => true,
    heroForKeys: () => "roman",
    target,
    onChoose: (hero, item) => chosen.push([hero, item.id]),
    onUse: (seat, item) => used.push([seat, item.id]),
  });
}

beforeEach(() => {
  installDom();
  useStorage(fakeStorage());
  windows();
});

const all = (cls) => root.querySelectorAll(`.${cls}`);
const one = (cls) => root.querySelector(`.${cls}`);
const press = (key) => target.fire("keydown", keyEvent(key));
const tabs = () => one("hw-tabs").children;
const bookTab = () => tabs().find((b) => b.textContent === "Spellbook (K)");
const tileOf = (id) => all("tile").find((t) => t.dataset.id === id);
const clickTile = (id) => tileOf(id).dispatch("click", { stopPropagation() {} });

test("K opens Roman's spellbook: every spell a tile with its name, in its shelf, the slots of level 1", () => {
  press("k");
  assert.equal(root.hidden, false);
  assert.deepEqual(w.showing(), { hero: "roman", view: "spellbook" });
  assert.equal(bookTab().hidden, false);
  assert.ok(bookTab().classList.contains("chosen"));
  assert.equal(all("sb-spell").length, 9);
  assert.deepEqual(
    all("sb-shelf").map((s) => s.querySelector("h5").children[0].textContent),
    ["Cantrips", "Level 1", "Not prepared"],
  );
  assert.match(all("sb-shelf")[1].textContent, /1 of 2 slots/);
  assert.deepEqual(
    all("sb-name").map((n) => n.textContent),
    [
      "Fire Bolt",
      "Ray of Frost",
      "Light",
      "Magic Missile",
      "Mage Armor",
      "Thunderwave",
      "Chromatic Orb",
      "Ice Knife",
      "Burning Hands",
    ],
  );
  assert.match(one("sh-cast").textContent, /13.*save DC.*\+5.*spell attack/);
  assert.ok(tileOf("ice-knife").classList.contains("spent"));
  assert.equal(
    all("sb-tag")
      .map((t) => t.textContent)
      .join(","),
    "not in play yet,not in play yet,not prepared,not prepared",
  );
  press("k");
  assert.equal(root.hidden, true);
});

test("the head's Spellbook and the sheet's Open spellbook open it; I switches to the inventory", () => {
  w.open("roman");
  one("sh-openbook").click();
  assert.equal(w.showing().view, "spellbook");
  bookTab().click();
  assert.equal(w.showing().view, "spellbook");
  press("i");
  assert.equal(w.showing().view, "inventory");
  bookTab().click();
  assert.equal(w.showing().view, "spellbook");
});

test("a hero with no spells has no Spellbook button; K says so as a toast and opens nothing", () => {
  w.open("dottie-ironmuffin");
  assert.equal(bookTab().hidden, true);
  assert.equal(one("sh-openbook"), null);
  press("k");
  assert.deepEqual(toasts, ["Dottie Ironmuffin casts no spells."]);
  assert.deepEqual(w.showing(), { hero: "dottie-ironmuffin", view: "sheet" });
  w.close();
  w.open("dottie-ironmuffin", "spellbook");
  assert.equal(root.hidden, true);
  assert.equal(toasts.length, 2);
});

test("my own hero: a foe spell is chosen for the panel; a dim one does nothing", () => {
  w.open("roman", "spellbook");
  clickTile("fire-bolt");
  assert.deepEqual(chosen, [["roman", "fire-bolt"]]);
  clickTile("ice-knife");
  clickTile("chromatic-orb"); // prepared, but the snapshot has no entry for it: not in play yet
  assert.equal(chosen.length, 1);
  assert.deepEqual(used, []);
});

test("on Roman's turn a spell aimed at himself is cast at once and the window closes", () => {
  state.fight = { round: 1, order: ["roman"], at: 0, current: "roman" };
  w.open("roman", "spellbook");
  clickTile("mage-armor");
  assert.deepEqual(used, [[1, "mage-armor"]]);
  assert.equal(root.hidden, true);
});

test("on another's turn the book waits; anyone else's book is read only", () => {
  state.fight = { round: 1, order: ["nina", "roman"], at: 0, current: "nina" };
  w.open("roman", "spellbook");
  assert.ok(tileOf("fire-bolt").classList.contains("spent"));
  clickTile("fire-bolt");
  state.fight = null;
  state.figures.find((f) => f.id === "nina").attacks = [entry("vicious-mockery", "cantrip", "foe", "save")];
  w.open("nina", "spellbook");
  assert.equal(one("sb-hint").textContent, "Only Sam casts Nina's spells.");
  assert.equal(tileOf("vicious-mockery").classList.contains("spent"), false);
  clickTile("vicious-mockery");
  assert.deepEqual([chosen, used], [[], []]);
});

test("the hooks: a chosen spell is the panel's choice, the window closes, the picker moves to that hero's seat", () => {
  const picks = [];
  const done = [];
  const picker = {
    value: "2",
    options: [{ value: "1" }, { value: "2" }],
    dispatchEvent: (event) => done.push(`picked ${picker.value} (${event.type})`),
  };
  const hooks = makeBookHooks({
    choice: {
      toggle(hero, id) {
        picks.push([hero, id]);
        return true;
      },
    },
    latest: () => state,
    picker,
    repaint: () => done.push("repaint"),
    close: () => done.push("close"),
    use: (seat, item) => done.push(`use ${seat} ${item.id}`),
  });
  hooks.onChoose("roman", { id: "fire-bolt" });
  assert.deepEqual(picks, [["roman", "fire-bolt"]]);
  assert.deepEqual(done, ["close", "picked 1 (change)", "repaint"]);
  hooks.onUse(1, { id: "mage-armor" });
  assert.equal(done.at(-1), "use 1 mage-armor");
});

// Review finding 9: the book shows the chosen spell with the gold ring, and a click on it lets go of it.
test("the hooks: a click on the spell already chosen lets go of it, and the book stays open", () => {
  const choice = makeAttackChoice();
  const done = [];
  const hooks = makeBookHooks({
    choice,
    latest: () => state,
    picker: null,
    repaint: () => done.push("repaint"),
    close: () => done.push("close"),
    use: () => {},
  });
  assert.equal(hooks.onChoose("roman", { id: "fire-bolt" }), true);
  assert.deepEqual(hooks.held(), { hero: "roman", id: "fire-bolt" });
  assert.equal(hooks.onChoose("roman", { id: "fire-bolt" }), false);
  assert.equal(choice.held(), null);
  assert.deepEqual(done, ["close", "repaint", "repaint"]);
});

test("the book rings the chosen spell; a click on it lets go and takes the ring away, the window open", () => {
  const choice = makeAttackChoice();
  choice.pick("roman", "fire-bolt");
  w = makeHeroWindows({
    root,
    latest: () => state,
    meId: () => ME,
    post: async () => ({ ok: true }),
    toast: () => {},
    portraitOf: (id) => `/art/portraits/${id}.jpg`,
    canOpen: () => true,
    heroForKeys: () => "roman",
    target,
    onChoose: (hero, item) => choice.toggle(hero, item.id),
    held: () => choice.held(),
  });
  w.open("roman", "spellbook");
  assert.ok(tileOf("fire-bolt").classList.contains("chosen"));
  assert.equal(tileOf("ray-of-frost").classList.contains("chosen"), false);
  clickTile("fire-bolt");
  assert.equal(choice.held(), null);
  assert.equal(root.hidden, false);
  assert.equal(tileOf("fire-bolt").classList.contains("chosen"), false);
});
