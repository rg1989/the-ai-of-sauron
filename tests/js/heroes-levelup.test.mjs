// The level-up card (docs/heroes.md sections 4 and 6): one card a level, in turn, with the new level and its
// gains; my own hero's card asks for the waiting picks and posts the level command; another player's hero's card
// says who chooses; the sheet's Level up opens the picks only. The player shows the card at the level_up cue.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { makeLevelUp } from "../../web/js/ui/heroes/levelup.js";
import { createPlayer } from "../../web/js/play/player.js";
import { ME, heroState } from "../../web/dev/fixtures/heroes.js";
import { LEVEL_BEATS, withPicks } from "../../web/dev/fixtures/hero-play.js";

let root;
let state;
let posted;
let answer;
let timers;
let cards;

const flush = () => new Promise((done) => setImmediate(done));

beforeEach(() => {
  installDom();
  root = el();
  state = withPicks(heroState());
  posted = [];
  answer = { ok: true };
  timers = [];
  cards = makeLevelUp({
    root,
    latest: () => state,
    meId: () => ME,
    post: async (route, body) => {
      posted.push([route, body]);
      return answer;
    },
    delay: 0,
    wait: (ms) =>
      new Promise((done) => {
        if (ms) timers.push(done);
        else done();
      }),
  });
});

const text = () => root.textContent;
// the picker paints itself again after each change: the + of Strength is found anew each time
const strengthUp = () =>
  root
    .querySelectorAll(".pk-step")
    .filter((b) => b.textContent === "+")[0]
    .click();
const button = (label) => root.all().find((n) => n.tagName === "BUTTON" && n.textContent === label);

test("a card shows the new level, the hero and its gains, and goes at Continue", async () => {
  state.figures.find((f) => f.id === "roman").sheet.pending = null;
  await cards.show(LEVEL_BEATS[0]);
  assert.equal(root.hidden, false);
  assert.match(text(), /Level up!/);
  assert.match(text(), /Roman/);
  assert.match(text(), /Hit points \+6/);
  button("Continue").click();
  assert.equal(root.hidden, true);
});

test("two levels come one card after the other", async () => {
  state.figures.forEach((f) => (f.sheet.pending = null));
  await cards.show(LEVEL_BEATS[0]);
  await cards.show(LEVEL_BEATS[2]);
  assert.match(text(), /Roman/);
  button("Continue").click();
  assert.match(text(), /Nina/);
  timers.shift()(); // the first card's own time is up: it is gone already, the second stays
  await flush();
  assert.match(text(), /Nina/);
});

test("my hero's card asks for the picks and sends them all at once", async () => {
  await cards.show(LEVEL_BEATS[1]); // Dottie, the Ability Score Improvement
  const choose = button("Choose");
  assert.equal(choose.disabled, true);
  strengthUp();
  strengthUp();
  assert.equal(button("Choose").disabled, false);
  button("Choose").click();
  await flush();
  assert.deepEqual(posted, [["level", { seat: 2, picks: { asi: { str: 2 } } }]]);
  assert.equal(root.hidden, true);
});

test("a refused answer stays on the card in the server's words", async () => {
  answer = { ok: false, error: "Strength cannot go above 20." };
  await cards.show(LEVEL_BEATS[1]);
  strengthUp();
  strengthUp();
  button("Choose").click();
  await flush();
  assert.match(text(), /Strength cannot go above 20\./);
  assert.equal(root.hidden, false);
});

test("another player's hero: the card says who chooses, and offers no picker", async () => {
  await cards.show(LEVEL_BEATS[2]);
  assert.match(text(), /Sam chooses the new picks/);
  assert.equal(root.querySelector(".pk-pick"), null);
});

test("the sheet's Level up opens the picks only", () => {
  cards.openPicks("roman");
  assert.match(text(), /Choices for the new level/);
  assert.equal(root.querySelectorAll(".pk-pick").length, 2);
  button("Later").click();
  assert.equal(root.hidden, true);
});

test("the player brings the card with the level_up cue and waits only for the board", async () => {
  const shown = [];
  const player = createPlayer({
    voice: {},
    subtitles: {},
    log: {},
    dice: {},
    cutscene: {},
    board: { settled: () => null, frame: () => {}, cue: async () => "played" },
    toast: null,
    speakerKind: () => "figure",
    levelUp: { show: (beat) => shown.push(beat.who) },
  });
  assert.equal(await player.play({ seq: 4, kind: "cue", ...LEVEL_BEATS[0] }), "played");
  assert.deepEqual(shown, ["roman"]);
});

test("Choose is disabled during post('level', ...) so double-clicking does not double-submit", async () => {
  let resolvePost;
  const localRoot = el();
  const localPosted = [];
  const localCards = makeLevelUp({
    root: localRoot,
    latest: () => state,
    meId: () => ME,
    post: (route, body) => {
      localPosted.push([route, body]);
      return new Promise((r) => (resolvePost = r));
    },
    delay: 0,
    wait: () => Promise.resolve(),
  });
  await localCards.show(LEVEL_BEATS[1]);
  const plus = () =>
    localRoot
      .querySelectorAll(".pk-step")
      .filter((b) => b.textContent === "+")[0]
      .click();
  plus();
  plus();
  const choose = localRoot.all().find((n) => n.tagName === "BUTTON" && n.textContent === "Choose");
  choose.click();
  assert.equal(choose.disabled, true, "disabled while post is in flight");
  choose.click();
  assert.equal(localPosted.length, 1);
  resolvePost({ ok: false, error: "Try again." });
  await flush();
  assert.equal(choose.disabled, false, "re-enabled after refusal");
});

test("leaving play phase closes the level-up card and clears queued cards", async () => {
  state.figures.forEach((f) => (f.sheet.pending = null));
  await cards.show(LEVEL_BEATS[0]);
  await cards.show(LEVEL_BEATS[2]);
  assert.equal(cards.isOpen(), true);
  cards.render({ ...state, phase: "lobby" });
  assert.equal(cards.isOpen(), false);
  assert.equal(root.hidden, true);
});

test("Escape dismisses the open level-up card and stops propagation", async () => {
  const listeners = [];
  const target = {
    addEventListener: (type, fn) => type === "keydown" && listeners.push(fn),
    removeEventListener: () => {},
  };
  const localRoot = el();
  const localCards = makeLevelUp({
    root: localRoot,
    latest: () => state,
    meId: () => ME,
    post: async () => ({ ok: true }),
    delay: 0,
    wait: () => Promise.resolve(),
    target,
  });
  localCards.openPicks("roman");
  assert.equal(localCards.isOpen(), true);
  let prevented = 0;
  let stopped = 0;
  listeners[0]({
    key: "Escape",
    preventDefault: () => (prevented += 1),
    stopImmediatePropagation: () => (stopped += 1),
  });
  assert.equal(localCards.isOpen(), false);
  assert.equal(localRoot.hidden, true);
  assert.equal(prevented, 1);
  assert.equal(stopped, 1);
});
