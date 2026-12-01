// The DM's ready replies (docs/action-panel.md section 1): 0 to 4 short lines from the snapshot as pill buttons;
// a click sends the line at once as my selected hero's words, exactly like typing it and pressing Send. Disabled
// while the floor is closed, and in a fight when it is not my turn; gone when the list is empty or missing; none
// for a screen that only watches.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { makeReplies, repliesView } from "../../web/js/ui/replies.js";

const LINES = ["Ask Nib where the pie went", "Draw my sword", "Back away slowly"];

function snapshot(extra = {}) {
  return {
    phase: "play",
    seats: [
      { id: 1, hero: "roman", played_by: "host" },
      { id: 2, hero: "nina", played_by: "sam" },
    ],
    figures: [
      { id: "roman", name: "Roman" },
      { id: "nina", name: "Nina" },
      { id: "gorp", name: "Gorp" },
    ],
    fight: null,
    floor: { open: true },
    replies: LINES,
    ...extra,
  };
}

const fightAt = (current) => ({ round: 1, order: ["roman", "gorp", "nina"], at: 0, current });

test("the snapshot's lines, enabled while the floor is open", () => {
  assert.deepEqual(repliesView(snapshot(), "host"), { lines: LINES, enabled: true, why: "" });
});

test("an old snapshot with no replies, or a watcher, shows none", () => {
  const old = snapshot();
  delete old.replies;
  assert.deepEqual(repliesView(old, "host").lines, []);
  assert.deepEqual(repliesView(snapshot(), "nobody").lines, []);
  assert.deepEqual(repliesView(snapshot({ replies: ["", 4, "Hide"] }), "host").lines, ["Hide"]);
  assert.equal(repliesView(snapshot({ replies: [...LINES, "a", "b"] }), "host").lines.length, 4);
});

test("closed floor or another's turn in a fight: the lines show, disabled, with the reason", () => {
  const closed = repliesView(snapshot({ floor: { open: false, why: "The DM is speaking." } }), "host");
  assert.equal(closed.enabled, false);
  assert.equal(closed.why, "The DM is speaking.");
  const theirs = repliesView(snapshot({ fight: fightAt("gorp") }), "host");
  assert.equal(theirs.enabled, false);
  assert.equal(theirs.why, "Gorp's turn");
  assert.equal(repliesView(snapshot({ fight: fightAt("roman") }), "host").enabled, true);
});

let root;
let said;
let replies;
beforeEach(() => {
  installDom();
  root = el();
  said = [];
  replies = makeReplies({ root, say: (text) => said.push(text) });
});

const pills = () => root.querySelectorAll(".reply");

test("each line is a pill; a click says it as my hero's words", () => {
  replies.render(repliesView(snapshot(), "host"));
  assert.equal(root.hidden, false);
  assert.deepEqual(
    pills().map((p) => p.textContent),
    LINES,
  );
  pills()[1].click();
  assert.deepEqual(said, ["Draw my sword"]);
});

test("a disabled pill says nothing; no lines hide the row", () => {
  replies.render(repliesView(snapshot({ floor: { open: false, why: "Wait." } }), "host"));
  assert.ok(pills().every((p) => p.disabled));
  pills()[0].click();
  assert.deepEqual(said, []);
  replies.render(repliesView(snapshot({ replies: [] }), "host"));
  assert.equal(root.hidden, true);
  replies.render(null);
  assert.equal(root.hidden, true);
});

test("a new state with the same lines keeps the same pills, so a click is never lost", () => {
  replies.render(repliesView(snapshot(), "host"));
  const first = pills()[0];
  replies.render(repliesView(snapshot({ floor: { open: false, why: "Wait." } }), "host"));
  assert.equal(pills()[0], first);
  assert.equal(first.disabled, true);
});
