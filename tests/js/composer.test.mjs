// The composer: Enter sends what I typed for my seat; a refusal (409 with a reason) keeps the draft and shows the
// reason under the box; while the floor is closed the box shows why as its placeholder and still lets me type; the
// hero picker shows only when I play more than one seat.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { makeComposer } from "../../web/js/ui/composer.js";

const seat = (id, hero, playedBy = "host") => ({
  id,
  hero,
  owner: playedBy,
  played_by: playedBy,
  online: true,
});

const state = (extra = {}) => ({
  phase: "play",
  seats: [seat(1, "roman"), seat(2, "nina", "c-1")],
  figures: [
    { id: "roman", name: "Roman" },
    { id: "nina", name: "Nina" },
  ],
  fight: null,
  floor: { open: true, why: null, busy: null },
  ...extra,
});

let parts;
let answers;
let posted;

function composer() {
  parts = { form: el("form"), draft: el("textarea"), picker: el("select"), note: el() };
  posted = [];
  answers = [];
  const post = async (route, body) => {
    posted.push([route, body]);
    return answers.shift() || { ok: true };
  };
  return makeComposer({ ...parts, meId: () => "host", post });
}

beforeEach(() => installDom());

const tick = () => new Promise((r) => setTimeout(r, 0));
const enter = () => parts.draft.dispatch("keydown", { key: "Enter", shiftKey: false, isComposing: false });

test("Enter sends the draft for my seat and clears the box", async () => {
  const box = composer();
  box.render(state());
  parts.draft.value = "I knock on the door";
  enter();
  await tick();
  assert.deepEqual(posted, [["say", { seat: 1, text: "I knock on the door" }]]);
  assert.equal(parts.draft.value, "");
});

test("a refusal keeps the draft and shows the reason under the box", async () => {
  const box = composer();
  box.render(state());
  answers.push({ ok: false, status: 409, error: "The DM is still answering." });
  parts.draft.value = "I climb the tower";
  enter();
  await tick();
  assert.equal(parts.draft.value, "I climb the tower");
  assert.equal(parts.note.textContent, "The DM is still answering.");
});

test("while the floor is closed the box shows why and still lets me type", () => {
  const box = composer();
  box.render(state({ floor: { open: false, why: "Waiting for Nina's screen.", busy: "screens" } }));
  assert.equal(parts.draft.placeholder, "Waiting for Nina's screen.");
  assert.ok(!parts.draft.disabled);
  assert.ok(!parts.draft.readOnly);
});

test("while my own screen still plays the answer, the box says so, not my own name (play-1)", () => {
  const box = composer();
  const why = "Waiting for Roman's and Nina's screens.";
  box.render(state({ floor: { open: false, why, busy: "screens", waiting: ["host", "c-2"] } }));
  assert.equal(parts.draft.placeholder, "The answer is still playing.");
  box.render(
    state({ floor: { open: false, why: "Waiting for Nina's screen.", busy: "screens", waiting: ["c-2"] } }),
  );
  assert.equal(parts.draft.placeholder, "Waiting for Nina's screen.");
});

test("the hero picker shows only when I play more than one seat", () => {
  const box = composer();
  box.render(state());
  assert.equal(parts.picker.hidden, true);
  box.render(state({ seats: [seat(1, "roman"), seat(2, "nina")] }));
  assert.equal(parts.picker.hidden, false);
  assert.equal(parts.picker.children.length, 2);
});

test("spoken words land in the box as a draft, after what is there", () => {
  const box = composer();
  box.render(state());
  parts.draft.value = "I say";
  box.addDraft("hello there");
  assert.equal(parts.draft.value, "I say hello there");
  assert.equal(posted.length, 0);
});

test("a click on someone starts my words to them, before what I had typed", () => {
  const box = composer();
  box.render(state());
  box.startWords("Maple, ");
  assert.equal(parts.draft.value, "Maple, ");
  parts.draft.value = "have you seen my pie?";
  box.startWords("Nib, ");
  assert.equal(parts.draft.value, "Nib, have you seen my pie?");
});

test("choosing another hero in the picker selects that seat and tells the action panel", () => {
  parts = { form: el("form"), draft: el("textarea"), picker: el("select"), note: el() };
  const told = [];
  const box = makeComposer({
    ...parts,
    meId: () => "host",
    post: async () => ({ ok: true }),
    onSeat: () => told.push(1),
  });
  box.render(state({ seats: [seat(1, "roman"), seat(2, "nina")] }));
  parts.picker.value = "2";
  parts.picker.dispatch("change");
  assert.equal(box.seat(), 2);
  assert.deepEqual(told, [1]);
});
