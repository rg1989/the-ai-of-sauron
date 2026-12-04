// A cutscene: the title card with its backdrop for 2.5 s, then letterbox bars over the board until the off beat.
// A reconnect in the middle keeps the bars, with the title when this page saw the cutscene begin.
import { test, mock, beforeEach, afterEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { makeCutscene } from "../../web/js/ui/cutscene.js";
import { TITLE_MS } from "../../web/js/play/timing.js";

let card;
let bars;

beforeEach(() => {
  installDom();
  card = el();
  card.append(el("div", "tc-back"), el("div", "tc-title"));
  bars = el();
  bars.append(el("span", "cs-title"));
  mock.timers.enable({ apis: ["setTimeout"] });
});

afterEach(() => mock.timers.reset());

const flush = async () => {
  for (let i = 0; i < 5; i++) await Promise.resolve();
};
const cine = () => document.body.classList.contains("cine");
const beat = { kind: "cutscene", on: true, id: "toll-gate", title: "The Toll Gate", backdrop: "/art/x.jpg" };

// Owner, 2026-11-22: "cutscenes should be cinematic": the painting stays the whole scene, slowly moving; the title
// goes after TITLE_MS; the off beat takes the painting away.
test("the painting stays for the whole scene; its title goes after TITLE_MS; the off beat ends it", async () => {
  const cutscene = makeCutscene({ card, bars });
  let ended = false;
  cutscene.open(beat).then(() => (ended = true));
  assert.equal(card.hidden, false);
  assert.equal(card.querySelector(".tc-title").textContent, "The Toll Gate");
  assert.match(card.querySelector(".tc-back.on").style.backgroundImage, /x\.jpg/);
  mock.timers.tick(TITLE_MS);
  await flush();
  assert.equal(ended, true);
  assert.ok(card.querySelector(".tc-title").classList.contains("gone"), "the title fades");
  assert.equal(card.hidden, false, "the painting stays");
  assert.equal(cine(), true);
  cutscene.close(beat);
  assert.equal(cine(), false);
  mock.timers.tick(1000);
  await flush();
  assert.equal(card.hidden, true);
});

test("a second still of the same scene cross-fades in; the title does not show again", async () => {
  const cutscene = makeCutscene({ card, bars });
  cutscene.open(beat);
  mock.timers.tick(TITLE_MS);
  await flush();
  cutscene.open({ ...beat, backdrop: "/art/y.jpg" });
  assert.match(card.querySelector(".tc-back.on").style.backgroundImage, /y\.jpg/);
  assert.equal(card.querySelectorAll(".tc-back.on").length, 1);
  assert.ok(card.querySelector(".tc-title").classList.contains("gone"));
});

test("a speaker's face slides in while they speak, from alternating sides; the narrator shows none", () => {
  const faces = { luca: "/art/faces/luca.jpg", lord: "/art/faces/lord.jpg" };
  const cutscene = makeCutscene({ card, bars, faceOf: (id) => faces[id] || null });
  cutscene.open(beat);
  cutscene.speak({ by: "luca", name: "Captain Luca Brandt" });
  const who = card.querySelector(".tc-speaker");
  assert.ok(who.classList.contains("on"));
  assert.match(who.querySelector("img").getAttribute("src"), /luca/);
  assert.equal(who.querySelector(".tc-name").textContent, "Captain Luca Brandt");
  const side = who.classList.contains("right");
  cutscene.speak({ by: "lord", name: "Lord Aurel Varga" });
  assert.notEqual(who.classList.contains("right"), side, "another speaker comes from the other side");
  cutscene.speak({ by: "narrator", name: "" });
  assert.ok(!who.classList.contains("on"));
});

test("a reconnect in the middle keeps the bars and the title this page saw", async () => {
  const cutscene = makeCutscene({ card, bars });
  cutscene.open(beat);
  bars.querySelector(".cs-title").textContent = "";
  cutscene.sync({ cutscene: "toll-gate" });
  assert.equal(cine(), true);
  assert.equal(bars.querySelector(".cs-title").textContent, "The Toll Gate");
  cutscene.sync({ cutscene: null });
  assert.equal(cine(), false);
});

test("a page opened in the middle of a cutscene shows the bars without a title", () => {
  const cutscene = makeCutscene({ card, bars });
  cutscene.sync({ cutscene: "toll-gate" });
  assert.equal(cine(), true);
  assert.equal(bars.querySelector(".cs-title").textContent, "");
});

test("reset hides the title card cleanly and cancels an in-flight open", async () => {
  const cutscene = makeCutscene({ card, bars });
  cutscene.open(beat);
  assert.equal(card.hidden, false);
  cutscene.reset();
  assert.equal(card.hidden, true);
  assert.equal(card.classList.contains("out"), false);
  // Start a new cutscene; the cancelled first open's timers must not interfere
  cutscene.open({ ...beat, id: "second", title: "Second Act" });
  mock.timers.tick(TITLE_MS - 10);
  await flush();
  assert.equal(card.hidden, false);
  assert.equal(card.classList.contains("out"), false);
});

// The curtain (play/curtain.js; owner, 2026-12-01): the off beat does not show an empty or half-loaded board. The
// painting and the put-away controls stay until `until` ends (the board stands), then the painting fades.
test("the off beat keeps the painting and the controls away until the board stands", async () => {
  const cutscene = makeCutscene({ card, bars });
  cutscene.open(beat);
  let stands;
  let ended = false;
  cutscene.close({ until: () => new Promise((r) => (stands = r)) }).then(() => (ended = true));
  await flush();
  assert.equal(cutscene.active(), false, "the scene is over: the board may load behind the painting");
  assert.equal(card.hidden, false);
  assert.equal(document.body.classList.contains("cine-full"), true);
  assert.equal(cine(), true);
  stands();
  await flush();
  assert.equal(document.body.classList.contains("cine-full"), false);
  assert.equal(cine(), false);
  mock.timers.tick(1000);
  await flush();
  assert.equal(card.hidden, true);
  assert.equal(ended, true);
});

test("a scene that opens while the painting waits for the board keeps the painting", async () => {
  const cutscene = makeCutscene({ card, bars });
  cutscene.open(beat);
  let stands;
  cutscene.close({ until: () => new Promise((r) => (stands = r)) });
  await flush();
  cutscene.open({ ...beat, id: "pass-closes", title: "The Pass Closes" });
  stands();
  await flush();
  mock.timers.tick(1000);
  await flush();
  assert.equal(card.hidden, false);
  assert.equal(document.body.classList.contains("cine-full"), true);
  assert.equal(cutscene.active(), true);
});
