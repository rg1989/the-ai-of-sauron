// The hero windows (docs/heroes.md section 6) on the fixtures of section 2: the sheet shows every part, a
// caster's spells with slot pips, features "not in play yet", the warnings; the inventory has the slots on both
// sides and the bag; my own heroes get the menu and the drag, another player's hero none; a menu choice and a
// drag post {seat, do, item, slot}; a refusal is shown; C, I and Esc open, switch and close, and no other key
// reaches the game while it is open.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { fakeStorage, fakeTarget, keyEvent, useStorage } from "./settings-fakes.mjs";
import { makeHeroWindows } from "../../web/js/ui/heroes/hero-window.js";
import { ME, heroState } from "../../web/dev/fixtures/heroes.js";

let w;
let root;
let target;
let state;
let posted;
let toasts;
let answer;
let canOpen;

function windows() {
  root = el();
  target = fakeTarget();
  state = heroState();
  posted = [];
  toasts = [];
  answer = { ok: true };
  canOpen = true;
  w = makeHeroWindows({
    root,
    latest: () => state,
    meId: () => ME,
    post: async (route, body) => {
      posted.push([route, body]);
      return answer;
    },
    toast: (text, options) => toasts.push([text, options]),
    portraitOf: (id) => `/art/portraits/runaway-bestiary/${id}.jpg`,
    canOpen: () => canOpen,
    heroForKeys: () => "dottie-ironmuffin",
    target,
  });
}

beforeEach(() => {
  installDom();
  useStorage(fakeStorage());
  windows();
});

const all = (cls) => root.querySelectorAll(`.${cls}`);
const one = (cls) => root.querySelector(`.${cls}`);
const text = (cls) => one(cls).textContent;
const tick = () => new Promise((r) => setTimeout(r, 0));
const press = (key, extra = {}) => target.fire("keydown", keyEvent(key, extra));

function noNulls(node) {
  for (const child of node.children) {
    assert.ok(child && child.tagName, "a child that is not an element");
    noNulls(child);
  }
  assert.ok(!/\bnull\b|\bundefined\b|NaN/.test(node.text), `a node reads "${node.text}"`);
}

test("Roman's sheet: numbers, six abilities with saves, 18 skills, attacks, spells with slot pips, features", () => {
  w.open("roman");
  assert.equal(root.hidden, false);
  assert.equal(text("hw-name"), "Roman");
  assert.equal(text("hw-sub"), "Elf Wizard · Level 1 · Sage");
  assert.equal(all("sh-ab").length, 6);
  assert.equal(all("sh-save").length, 6);
  assert.equal(all("sh-save").filter((n) => n.classList.contains("pro")).length, 2);
  assert.equal(all("sh-sk").length, 18);
  assert.match(one("sh-stats").textContent, /11.*\+1.*\+2.*7squares.*6\/ 8/);
  assert.equal(all("sh-atk").length, 1);
  assert.equal(all("sh-spell").length, 9);
  assert.deepEqual(
    one("slot").children.map((pip) => pip.className),
    ["full", "spent"],
  );
  assert.match(one("sh-magic").textContent, /In the spellbook/);
  assert.match(one("sh-magic").textContent, /4 of 4 · changed after a long rest/);
  const later = all("sh-feat").filter((n) => n.classList.contains("later"));
  assert.equal(later.length, 3);
  assert.match(later[0].textContent, /not in play yet/);
  assert.equal(one("sh-warn"), null);
  assert.equal(text("hw-who"), "");
  noNulls(root);
});

test("a fighter with no spells has no spell part; a hero in untrained armour shows its warning", () => {
  w.open("dottie-ironmuffin");
  assert.equal(one("sh-magic"), null);
  assert.equal(all("sh-slot").filter((n) => !n.classList.contains("empty")).length, 3);
  assert.match(one("sh-stats").textContent, /18/);
  w.open("nettle-quickpocket");
  assert.match(text("sh-warn"), /not trained in the chain shirt/);
  assert.equal(all("ex").filter((n) => n.classList.contains("sh-sk")).length, 2);
  noNulls(root);
});

test("another player's hero: everything to read, no controls, and a line says who may change it", () => {
  w.open("nina");
  assert.equal(text("hw-who"), "Only Sam can change this hero.");
  assert.equal(all("usable").length, 0);
  assert.equal(all("sh-spell").length, 6);
  w.open("nina", "inventory");
  assert.equal(all("usable").length, 0);
  all("inv-it")[0].dispatch("click", { clientX: 5, clientY: 5 });
  assert.equal(one("hw-menu").hidden, true);
});

test("the inventory: the portrait in the middle, the slots on both sides, the bag beside it", () => {
  w.open("roman", "inventory");
  const [left, right] = all("inv-col");
  assert.equal(left.children.length, 2); // right hand, armour
  assert.equal(right.children.length, 1); // left hand
  assert.match(left.textContent, /Right hand.*Quarterstaff/);
  assert.equal(one("inv-fig").style.backgroundImage, 'url("/art/portraits/runaway-bestiary/roman.jpg")');
  assert.equal(all("inv-it").length, 3);
  assert.match(text("hw-who"), /^8.5 lb carried/);
  noNulls(root);
});

test("a click on a bag item opens its menu; a choice posts the gear command", async () => {
  w.open("roman", "inventory");
  all("inv-it")[0].dispatch("click", { clientX: 40, clientY: 50 });
  const menu = one("hw-menu");
  assert.equal(menu.hidden, false);
  const labels = menu.querySelectorAll("button").map((b) => b.textContent);
  assert.deepEqual(labels, ["Equip in the right hand", "Equip in the left hand", "Drop"]);
  menu.querySelectorAll("button")[1].click();
  await tick();
  assert.deepEqual(posted, [["gear", { seat: 1, do: "equip", item: "dagger", slot: "left" }]]);
  assert.equal(menu.hidden, true);
});

test("a refusal shows at the pointer and in the window's line", async () => {
  answer = { ok: false, error: "Armour takes minutes to change: not in a fight." };
  w.open("dottie-ironmuffin", "inventory");
  const armour = all("gt-i").find((n) => n.parent.textContent.includes("Chain Mail"));
  armour.dispatch("click", { clientX: 10, clientY: 20 });
  one("hw-menu").querySelectorAll("button")[0].click(); // Take off
  await tick();
  assert.deepEqual(posted[0][1], { seat: 2, do: "stow", item: "chain-mail", slot: "body" });
  assert.equal(toasts[0][0], "Armour takes minutes to change: not in a fight.");
  assert.deepEqual(toasts[0][1], { at: { x: 10, y: 20 } });
  assert.equal(text("hw-msg"), "Armour takes minutes to change: not in a fight.");
});

test("a drag from the bag to the left hand equips; from a hand to the bag stows (the host covering Nettle)", async () => {
  w.open("nettle-quickpocket", "inventory");
  const pack = one("inv-pack");
  const leftHand = all("gt").find((n) => n.textContent.startsWith("Left hand") || n.dataset.drop === "left");
  all("inv-it")[1].dispatch("dragstart", { dataTransfer: { setData() {} } });
  leftHand.dispatch("dragover");
  assert.ok(leftHand.classList.contains("over"));
  leftHand.dispatch("drop");
  const rightTile = all("gt")
    .find((n) => n.dataset.drop === "right")
    .querySelector(".gt-i");
  rightTile.dispatch("dragstart", {});
  pack.dispatch("drop");
  await tick();
  assert.deepEqual(
    posted.map(([, body]) => body),
    [
      { seat: 3, do: "equip", item: "shortbow", slot: "left" },
      { seat: 3, do: "stow", item: "dagger", slot: "right" },
    ],
  );
});

test("C opens my hero's sheet, I switches to the inventory, I again closes; Esc closes", () => {
  assert.equal(press("c").stopped, true);
  assert.deepEqual(w.showing(), { hero: "dottie-ironmuffin", view: "sheet" });
  press("i");
  assert.deepEqual(w.showing(), { hero: "dottie-ironmuffin", view: "inventory" });
  press("i");
  assert.equal(w.showing(), null);
  assert.equal(root.hidden, true);
  press("i");
  assert.equal(press("Escape").stopped, true);
  assert.equal(w.isOpen(), false);
});

test("while open no other key reaches the game; while typing or when it may not open, C types", () => {
  w.open("roman");
  let stopped = false;
  press("w", { stopPropagation: () => (stopped = true) });
  assert.ok(stopped);
  w.close();
  assert.equal(press("c", { target: { tagName: "TEXTAREA" } }).stopped, false);
  canOpen = false;
  assert.equal(press("c").stopped, false);
  assert.equal(w.isOpen(), false);
});

test("a new snapshot redraws only when the hero changed; a hero gone from the board closes it", () => {
  w.open("roman");
  const before = one("sh-body");
  w.render(heroState());
  assert.equal(one("sh-body"), before);
  const next = heroState();
  next.figures[0].sheet.hp = 2;
  w.render(next);
  assert.notEqual(one("sh-body"), before);
  assert.match(one("sh-hp").textContent, /2\/ 8/);
  w.render({ ...next, figures: [] });
  assert.equal(w.isOpen(), false);
});

test("an attack's icon: the carried item's (a thrown dagger's too), a spell's, else a sword or a bow", async () => {
  const { attackIcon } = await import("../../web/js/ui/heroes/sheet.js");
  const sheet = heroState().figures[0].sheet;
  const turn = [{ id: "fire-bolt", group: "cantrip" }];
  assert.equal(attackIcon(sheet, { id: "quarterstaff", reach: "melee" }, turn), "it-staff");
  assert.equal(attackIcon(sheet, { id: "dagger-thrown", reach: "4 squares" }, turn), "it-dagger");
  assert.equal(attackIcon(sheet, { id: "fire-bolt", reach: "24 squares" }, turn), "spell");
  assert.equal(attackIcon(sheet, { id: "unarmed-strike", reach: "melee" }, turn), "sword");
  assert.equal(attackIcon(sheet, { id: "sling", reach: "6 squares" }), "bow");
});

test("the portrait shows the attacks of what the hands hold, three at most", async () => {
  const { heldAttacks } = await import("../../web/js/ui/heroes/inventory.js");
  const sheet = heroState().figures[2].sheet; // Nettle: a dagger and a shortsword in hand
  sheet.attacks.push({ id: "dagger-thrown" }, { id: "javelin" }, { id: "unarmed-strike" });
  assert.deepEqual(
    heldAttacks(sheet).map((a) => a.id),
    ["dagger", "shortsword", "dagger-thrown"],
  );
  sheet.gear.slots.forEach((s) => (s.item = null));
  assert.deepEqual(
    heldAttacks(sheet).map((a) => a.id),
    ["dagger"],
  );
});

// The critic: the sheet's Attacks still said "Quarterstaff"; it says what the tiles say (the entry's title).
test("the sheet's attacks are named by the snapshot's entry titles, else by their names", () => {
  state.figures.find((f) => f.id === "roman").attacks = [
    { id: "quarterstaff", name: "quarterstaff", title: "Quarterstaff Strike", group: "weapon" },
  ];
  w.open("roman");
  assert.equal(one("sh-atkn").querySelector("b").textContent, "Quarterstaff Strike");
  state.figures.find((f) => f.id === "roman").attacks = [];
  w.close();
  w.open("roman");
  assert.equal(one("sh-atkn").querySelector("b").textContent, "Quarterstaff");
});
