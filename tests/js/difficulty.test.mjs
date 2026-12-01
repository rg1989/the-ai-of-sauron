// The difficulty control (docs/SPEC.md 5a): four buttons for the host in the server's order, the chosen one marked
// with its about line; a guest sees one line and no button; an old server without the block hides it. A state with
// the same buttons keeps the same nodes, so a click is not lost. The calm note comes once per change.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { makeDifficulty, makeDifficultyNote, difficultyName } from "../../web/js/ui/difficulty.js";

const LEVELS = [
  { id: "story", name: "Story", about: "Foes are easy to hit and seldom hit you." },
  { id: "easy", name: "Easy", about: "Foes are a little easier than written." },
  { id: "standard", name: "Standard", about: "The foes as the book has them." },
  { id: "hard", name: "Hard", about: "Foes are harder to hit and hit more often." },
];

const state = (level = "story", extra = {}) => ({
  phase: "lobby",
  host: "host",
  difficulty: { level, levels: LEVELS },
  ...extra,
});

let root;
let posted;
let refused;
let refusedAt;
let accepted;
let answer;

function control(meId) {
  root = el();
  posted = [];
  refused = [];
  refusedAt = [];
  accepted = 0;
  answer = { ok: true };
  const post = async (route, body) => {
    posted.push([route, body]);
    return answer;
  };
  const onRefuse = (text, at) => {
    refused.push(text);
    refusedAt.push(at);
  };
  const onAccept = () => accepted++;
  return makeDifficulty({ root, post, meId: () => meId, onRefuse, onAccept });
}

beforeEach(() => installDom());

const buttons = () => root.querySelectorAll("button");
const tick = () => new Promise((r) => setTimeout(r, 0));
const chosen = () => buttons().filter((b) => b.attributes["aria-pressed"] === "true");

// A browser writes a null handed to append() as the text "null" and does not throw (LESSONS R38). fake-dom throws
// on it instead, so a stray null already fails there; this walk says so plainly.
function noNulls(node) {
  for (const child of node.children) {
    assert.ok(child && child.tagName, "a child that is not an element");
    noNulls(child);
  }
}

test("the host sees four buttons in the server's order, the chosen one marked, with its about line", () => {
  control("host").render(state("easy"));
  assert.equal(root.hidden, false);
  assert.deepEqual(
    buttons().map((b) => b.textContent),
    ["Story", "Easy", "Standard", "Hard"],
  );
  assert.deepEqual(
    buttons().map((b) => b.dataset.level),
    ["story", "easy", "standard", "hard"],
  );
  assert.deepEqual(chosen(), [buttons()[1]]);
  assert.ok(buttons()[1].classList.contains("chosen"));
  assert.ok(!buttons()[0].classList.contains("chosen"));
  assert.equal(buttons()[0].attributes["aria-pressed"], "false");
  assert.match(root.textContent, /Difficulty/);
  assert.equal(root.querySelector(".about").textContent, "Foes are a little easier than written.");
  noNulls(root);
});

test("a click on another level sends the difficulty command with that level", async () => {
  control("host").render(state("story"));
  buttons()[3].click();
  await tick();
  assert.deepEqual(posted, [["difficulty", { level: "hard" }]]);
});

test("a click on the chosen level sends nothing", async () => {
  control("host").render(state("story"));
  buttons()[0].click();
  await tick();
  assert.deepEqual(posted, []);
});

test("a refusal shows its reason the way every refusal does", async () => {
  control("host").render(state("story"));
  answer = { ok: false, error: "Only the host can do that." };
  buttons()[1].click();
  await tick();
  assert.deepEqual(refused, ["Only the host can do that."]);
});

test("a guest sees one line with the level and its about line, and no button", () => {
  control("c-1").render(state("standard"));
  assert.equal(root.hidden, false);
  assert.equal(buttons().length, 0);
  assert.equal(root.querySelector(".line").textContent, "Difficulty: Standard");
  assert.equal(root.querySelector(".about").textContent, "The foes as the book has them.");
  noNulls(root);
});

test("a new snapshot with the same level keeps the same button nodes, and the click still goes", async () => {
  const difficulty = control("host");
  difficulty.render(state("story"));
  const easy = buttons()[1];
  difficulty.render(state("story", { seq: 9, players: [{ id: "c-2" }] }));
  assert.equal(buttons()[1], easy);
  easy.click();
  await tick();
  assert.deepEqual(posted, [["difficulty", { level: "easy" }]]);
});

test("a new level moves the mark and the about line, on the same buttons", () => {
  const difficulty = control("host");
  difficulty.render(state("story"));
  const before = buttons();
  difficulty.render(state("hard"));
  assert.deepEqual(buttons(), before);
  assert.deepEqual(chosen(), [before[3]]);
  assert.ok(!before[0].classList.contains("chosen"));
  assert.equal(root.querySelector(".about").textContent, "Foes are harder to hit and hit more often.");
});

test("a guest's line follows a new level", () => {
  const difficulty = control("c-1");
  difficulty.render(state("story"));
  difficulty.render(state("easy"));
  assert.equal(root.querySelector(".line").textContent, "Difficulty: Easy");
});

test("a snapshot without a difficulty block hides the control, with no error", () => {
  const difficulty = control("host");
  difficulty.render(state("story"));
  difficulty.render({ phase: "lobby", host: "host" });
  assert.equal(root.hidden, true);
  assert.equal(buttons().length, 0);
  control("host").render({ phase: "play", host: "host", difficulty: null });
  assert.equal(root.hidden, true);
  control("host").render(null);
  assert.equal(root.hidden, true);
});

test("the level's name comes from the block, or from the id when the block has no such level", () => {
  assert.equal(difficultyName({ levels: LEVELS }, "hard"), "Hard");
  assert.equal(difficultyName({ levels: [] }, "brutal"), "Brutal");
  assert.equal(difficultyName(null, "easy"), "Easy");
});

const changed = (seq, level) => ({
  seq,
  kind: "state",
  what: "difficulty",
  level,
  state: state(level, { seq }),
});

test("the note shows once for a change, and not for the state the page loads with", () => {
  const notes = [];
  const note = makeDifficultyNote((text) => notes.push(text));
  note.hello({ state: state("story", { seq: 4 }) });
  note.beat(changed(4, "hard")); // already in the hello's state
  assert.deepEqual(notes, []);
  note.beat(changed(5, "easy"));
  note.beat(changed(5, "easy")); // the same beat again
  assert.deepEqual(notes, ["Difficulty: Easy"]);
  note.beat({ seq: 6, kind: "state", what: "turn", state: state("easy", { seq: 6 }) });
  note.beat({ seq: 7, kind: "line", by: "narrator", text: "Hello." });
  assert.deepEqual(notes, ["Difficulty: Easy"]);
});

test("the note reads the level from the beat when its state has no block", () => {
  const notes = [];
  const note = makeDifficultyNote((text) => notes.push(text));
  note.beat({ seq: 1, kind: "state", what: "difficulty", level: "standard", state: {} });
  assert.deepEqual(notes, ["Difficulty: Standard"]);
});

// page-code finding 7: two clicks on Hard before the new state came sent two commands, so every screen showed the
// note twice. A level on its way is not sent again; a refusal lets it be tried again.
test("a double click on a level sends the command once", async () => {
  control("host").render(state("story"));
  buttons()[3].click();
  buttons()[3].click();
  await tick();
  assert.deepEqual(posted, [["difficulty", { level: "hard" }]]);
});

test("after a refusal the same level can be tried again", async () => {
  control("host").render(state("story"));
  answer = { ok: false, error: "The server does not answer." };
  buttons()[1].click();
  await tick();
  answer = { ok: true };
  buttons()[1].click();
  await tick();
  assert.equal(posted.length, 2);
});

// page-code finding 8: Enter or Space fires a click at (0, 0) with detail 0; the refusal stands at the button.
test("a refusal after a keyboard press stands at the button; after a mouse click, at the pointer", async () => {
  control("host").render(state("story"));
  answer = { ok: false, error: "The server does not answer." };
  const easy = buttons()[1];
  easy.getBoundingClientRect = () => ({ left: 700, top: 650, width: 60, height: 26 });
  easy.dispatch("click", { detail: 0, clientX: 0, clientY: 0 });
  await tick();
  buttons()[2].dispatch("click", { detail: 1, clientX: 320, clientY: 410 });
  await tick();
  assert.deepEqual(refusedAt, [
    { x: 730, y: 650 },
    { x: 320, y: 410 },
  ]);
});

// page-code finding 9: the lobby's old refusal stayed above Begin after a later change went through.
test("a change that goes through tells onAccept, so the lobby can clear an old refusal", async () => {
  control("host").render(state("story"));
  answer = { ok: false, error: "The server does not answer." };
  buttons()[1].click();
  await tick();
  assert.equal(accepted, 0);
  answer = { ok: true };
  buttons()[1].click();
  await tick();
  assert.equal(accepted, 1);
});

// page-code finding 10: the group of buttons is read with a name.
test("the host's group of level buttons has a name", () => {
  control("host").render(state("story"));
  const group = root.querySelector(".levels");
  assert.equal(group.attributes.role, "group");
  assert.equal(group.attributes["aria-label"], "Difficulty");
});

// page-code finding 11: the buttons are made again when the host changes, both ways.
test("a guest who becomes host gets the buttons, and loses them when the host changes back", () => {
  const difficulty = control("c-1");
  difficulty.render(state("story"));
  assert.equal(buttons().length, 0);
  difficulty.render(state("story", { host: "c-1" }));
  assert.equal(buttons().length, 4);
  assert.equal(root.querySelector(".line"), null);
  difficulty.render(state("story"));
  assert.equal(buttons().length, 0);
  assert.equal(root.querySelector(".line").textContent, "Difficulty: Story");
  noNulls(root);
});
