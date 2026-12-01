// The rest and the level-up on the character sheet (docs/heroes.md section 6): my own hero's sheet may ask for a
// short or a long rest; while the party rests every sheet says so, my hero's has Spend a Hit Die (short) or the
// prepared-spell picker (long); a refusal shows in the server's words; "Level up" shows while my hero's picks wait
// and opens them.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { fakeStorage, fakeTarget, useStorage } from "./settings-fakes.mjs";
import { makeHeroWindows } from "../../web/js/ui/heroes/hero-window.js";
import { makeRestNote } from "../../web/js/ui/heroes/rest-note.js";
import { ME, heroState } from "../../web/dev/fixtures/heroes.js";
import { withPicks } from "../../web/dev/fixtures/hero-play.js";

let w;
let root;
let state;
let posted;
let answer;
let toasts;
let opened;

const flush = () => new Promise((done) => setImmediate(done));

beforeEach(() => {
  installDom();
  useStorage(fakeStorage());
  root = el();
  state = heroState();
  posted = [];
  toasts = [];
  opened = [];
  answer = { ok: true };
  w = makeHeroWindows({
    root,
    latest: () => state,
    meId: () => ME,
    post: async (route, body) => {
      posted.push([route, body]);
      return answer;
    },
    toast: (t) => toasts.push(t),
    portraitOf: (id) => `/art/${id}.jpg`,
    canOpen: () => true,
    heroForKeys: () => "roman",
    levelUp: { openPicks: (hero) => opened.push(hero) },
    target: fakeTarget(),
  });
});

const button = (label) => root.all().find((n) => n.tagName === "BUTTON" && n.textContent === label);
const rest = () => root.querySelector(".sh-rest");

test("my hero's sheet asks for a short or a long rest; another's sheet has no such buttons", async () => {
  w.open("dottie-ironmuffin", "sheet");
  button("Long rest").click();
  await flush();
  assert.deepEqual(posted, [["rest", { seat: 2, kind: "long" }]]);
  w.open("nina", "sheet");
  assert.equal(rest(), null);
});

test("a refused rest shows in the server's words", async () => {
  answer = { ok: false, error: "You cannot rest here: Gorp is watching." };
  w.open("dottie-ironmuffin", "sheet");
  button("Short rest").click();
  await flush();
  assert.match(root.querySelector(".hw-msg").textContent, /Gorp is watching/);
  assert.deepEqual(toasts, ["You cannot rest here: Gorp is watching."]);
});

test("during a short rest my sheet has Spend a Hit Die, and every sheet says the party rests", async () => {
  state.rest = "short";
  w.open("dottie-ironmuffin", "sheet");
  assert.match(rest().textContent, /The party takes a short rest/);
  const spend = root.querySelector(".sh-hitdie");
  assert.match(spend.textContent, /Spend a Hit Die \(d10/);
  spend.click();
  await flush();
  assert.deepEqual(posted, [["hit_die", { seat: 2 }]]);
  w.open("nina", "sheet");
  assert.match(rest().textContent, /short rest/);
  assert.equal(root.querySelector(".sh-hitdie"), null);
});

test("during a long rest a wizard's sheet has the prepared-spell picker and sends the prepare command", async () => {
  state.rest = "long";
  w.open("roman", "sheet");
  const on = root.querySelectorAll(".pk-opt").filter((o) => o.classList.contains("on"));
  assert.ok(on.length > 0);
  on[0].click(); // one fewer prepared
  button("Prepare these").click();
  await flush();
  const [route, body] = posted[0];
  assert.equal(route, "prepare");
  assert.equal(body.seat, 1);
  assert.equal(body.spells.length, on.length - 1);
});

test("in a fight the sheet offers no rest", () => {
  state.fight = { round: 1, order: [], at: 0, current: "roman" };
  w.open("roman", "sheet");
  assert.equal(rest(), null);
});

test("Level up shows while my hero's picks wait, and opens them; not on another player's hero", () => {
  withPicks(state);
  w.open("roman", "sheet");
  const level = root.querySelector(".hw-level");
  assert.equal(level.hidden, false);
  level.click();
  assert.deepEqual(opened, ["roman"]);
  w.open("nina", "sheet");
  assert.equal(root.querySelector(".hw-level").hidden, true);
  state.figures.find((f) => f.id === "roman").sheet.pending = null;
  w.open("roman", "sheet");
  assert.equal(root.querySelector(".hw-level").hidden, true);
});

test("the rest note shows on every screen while the party rests, and goes after", () => {
  const node = el();
  const note = makeRestNote(node);
  note.render({ rest: null });
  assert.equal(node.hidden, true);
  note.render({ rest: "long" });
  assert.equal(node.hidden, false);
  assert.match(node.textContent, /The party takes a long rest/);
  note.render({ rest: null });
  assert.equal(node.hidden, true);
});

test("a new snapshot during a long rest keeps an unfinished prepared-spell choice", () => {
  state.rest = "long";
  w.open("roman", "sheet");
  const at = root.querySelectorAll(".pk-opt").findIndex((o) => o.classList.contains("on"));
  root.querySelectorAll(".pk-opt")[at].click();
  const roman = state.figures.find((f) => f.id === "roman");
  state = {
    ...state,
    figures: state.figures.map((f) => (f === roman ? { ...f, sheet: { ...f.sheet, hp: 1 } } : f)),
  };
  w.render(state);
  assert.equal(root.querySelectorAll(".pk-opt")[at].classList.contains("on"), false);
  state = { ...state, rest: null };
  w.render(state);
  state = { ...state, rest: "long" };
  w.render(state);
  const fresh = root.querySelectorAll(".pk-opt")[at];
  assert.equal(fresh.classList.contains("on"), true, "a new rest starts from the hero's list");
});

test("a bard's sheet in a long rest says why there is no picker", () => {
  state.rest = "long";
  const nina = state.figures.find((f) => f.id === "nina");
  nina.sheet.spellcasting.changes = "level";
  state.seats.find((s) => s.hero === "nina").played_by = ME;
  w.open("nina", "sheet");
  assert.match(rest().textContent, /only when gaining a level/);
});
