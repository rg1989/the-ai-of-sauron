// The calm note of a quest (web/js/ui/quest-note.js), "New quest: <name>" or "Quest done: <name>": no longer on the
// beat's arrival but once the reply it came in has finished playing on this screen (docs/notes/loose-ends.md, piece
// 4g): the player holds the note when it plays the quest beat (web/js/play/player.js), and the session lets it go
// when nothing more waits to play (web/js/play/session.js). So the note never shows while the DM's line about the
// deed is still being spoken. The page's arrival notes (web/js/ui/notes.js) are the difficulty's and the heat's.
import { test } from "node:test";
import assert from "node:assert/strict";
import { makeHeldNotes, questNoteText } from "../../web/js/ui/quest-note.js";
import { makeNotes } from "../../web/js/ui/notes.js";
import { createPlayer } from "../../web/js/play/player.js";
import { makeSession } from "../../web/js/play/session.js";
import { makeStates } from "../../web/js/play/states.js";

const quest = (seq, what, extra = {}) => ({
  seq,
  kind: "state",
  what,
  quest: "tools",
  name: "The hunter's tools",
  state: { seq, quests: [] },
  ...extra,
});

test("a quest beat's note names the quest", () => {
  assert.equal(questNoteText(quest(5, "quest_open")), "New quest: The hunter's tools");
  assert.equal(questNoteText(quest(6, "quest_done")), "Quest done: The hunter's tools");
});

test("other beats have no quest note", () => {
  assert.equal(questNoteText({ seq: 1, kind: "state", what: "difficulty", level: "hard", state: {} }), "");
  assert.equal(questNoteText({ seq: 2, kind: "line", by: "narrator", text: "Quest done: nothing." }), "");
  assert.equal(questNoteText({ seq: 3, kind: "state", what: "zone_open", state: {} }), "");
});

test("a beat without a name takes it from its state's quests, else its id", () => {
  const named = { seq: 1, quests: [{ id: "tools", name: "The hunter's tools", state: "done" }] };
  assert.equal(
    questNoteText(quest(1, "quest_done", { name: undefined, state: named })),
    "Quest done: The hunter's tools",
  );
  assert.equal(
    questNoteText(quest(2, "quest_open", { name: undefined, quest: "crypt", state: { seq: 2 } })),
    "New quest: crypt",
  );
});

test("held notes show only when let go, each once, in order", () => {
  const shown = [];
  const held = makeHeldNotes((text) => shown.push(text));
  held.hold("New quest: A");
  held.hold("Quest done: B");
  assert.deepEqual(shown, []);
  held.flush();
  held.flush();
  assert.deepEqual(shown, ["New quest: A", "Quest done: B"]);
});

test("the page's arrival notes tell the difficulty, not the quests", () => {
  const notes = [];
  const all = makeNotes((text) => notes.push(text));
  all.hello({ state: { seq: 1 } });
  all.beat({ seq: 2, kind: "state", what: "difficulty", level: "hard", state: {} });
  all.beat(quest(3, "quest_done"));
  assert.deepEqual(notes, ["Difficulty: Hard"]);
});

function deferred() {
  let resolve;
  const promise = new Promise((r) => (resolve = r));
  return { promise, resolve };
}

// A real player and session on fake parts: each line holds until its voice is let go.
function screen() {
  const shown = [];
  const voices = [];
  const quiet = () => {};
  const player = createPlayer({
    voice: {
      playLine() {
        const d = deferred();
        voices.push(d.resolve);
        return d.promise;
      },
      stop: quiet,
      skip: quiet,
    },
    subtitles: { show: quiet, done: quiet },
    log: { add: quiet },
    dice: { show: quiet, hide: quiet },
    cutscene: { open: () => Promise.resolve(), close: quiet },
    board: { settled: () => null, frame: quiet, speaking: quiet, cue: () => Promise.resolve() },
    toast: quiet,
    speakerKind: () => "narrator",
    note: (text) => shown.push(text),
  });
  const session = makeSession({
    me: { id: null, name: "" },
    states: makeStates(),
    player,
    heard: { report: quiet },
    voice: { stop: quiet },
    subtitles: { clear: quiet },
    cutscene: { sync: quiet },
    log: { fill: quiet },
    lobby: { setName: quiet },
    speakerKind: () => "narrator",
  });
  session.hello({ me: {}, state: { v: 1, seq: 10 }, log: [] });
  return { session, shown, voices };
}

const flushed = async () => {
  for (let i = 0; i < 10; i++) await Promise.resolve();
};
const line = (seq, text) => ({ seq, kind: "line", by: "narrator", text, state: { v: seq } });

test("a quest done in the middle of a reply shows its note once the reply's last line has been spoken", async () => {
  const { session, shown, voices } = screen();
  session.beat(line(11, "Marta presses the stake into your hand."));
  session.beat(quest(12, "quest_done"));
  session.beat(line(13, "It is cold, and heavier than it looks."));
  await flushed();
  assert.deepEqual(shown, []); // the first line is being spoken
  voices[0]();
  await flushed();
  assert.deepEqual(shown, []); // the quest beat has played, but the line about the deed is being spoken
  voices[1]();
  await flushed();
  assert.deepEqual(shown, ["Quest done: The hunter's tools"]);
});

test("a quest beat with no line after it shows its note once it has played", async () => {
  const { session, shown } = screen();
  session.beat(quest(11, "quest_open"));
  await flushed();
  assert.deepEqual(shown, ["New quest: The hunter's tools"]);
});

test("a quest beat the hello's state already shows gives no note", async () => {
  const { session, shown } = screen();
  session.beat(quest(10, "quest_open"));
  await flushed();
  assert.deepEqual(shown, []);
});

const thinking = (seq) => ({ v: seq, floor: { open: false, why: "The DM is thinking.", busy: "dm" } });

test("a quest beat that plays before the rest of its reply has come waits for the job to end", async () => {
  const { session, shown, voices } = screen();
  session.beat(quest(11, "quest_done", { state: { ...thinking(11), quests: [] } })); // the reply's first beat
  await flushed();
  assert.deepEqual(shown, []); // played at once, but the DM's job is still running: more of the reply will come
  session.beat({ ...line(12, "The stake is yours."), state: thinking(12) });
  await flushed();
  voices[0]();
  await flushed();
  assert.deepEqual(shown, []);
  const screens = { v: 13, floor: { open: false, why: "Waiting for Nina.", busy: "screens" } };
  session.beat({ seq: 13, kind: "state", state: screens }); // the job ended: the floor waits for the screens
  await flushed();
  assert.deepEqual(shown, ["Quest done: The hunter's tools"]);
});
