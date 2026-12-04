// The stream on this screen: a hello shows its state and reports its seq heard at once (the floor may be waiting
// for this screen); a beat becomes the latest state on arrival, and once played its state is shown (the board
// syncs) and then its seq is reported heard.
import { test } from "node:test";
import assert from "node:assert/strict";
import { makeSession, streamHandlers } from "../../web/js/play/session.js";
import { makeStates } from "../../web/js/play/states.js";
import { makeHeard } from "../../web/js/net/heard.js";

function deferred() {
  let resolve;
  const promise = new Promise((r) => (resolve = r));
  return { promise, resolve };
}

function setup() {
  const events = [];
  const holds = new Map();
  const states = makeStates();
  states.onLatest((s) => events.push(`latest v${s.v}`));
  states.onShown((s) => events.push(`sync v${s.v}`));
  const quiet = () => {};
  const session = makeSession({
    me: { id: null, name: "" },
    states,
    player: {
      play(beat) {
        events.push(`play ${beat.seq}`);
        if (!beat.hold) return undefined;
        const d = deferred();
        holds.set(beat.seq, d);
        return d.promise;
      },
      cancel: quiet,
    },
    heard: { report: (seq) => events.push(`heard ${seq}`) },
    voice: { stop: quiet },
    subtitles: { clear: quiet },
    cutscene: { sync: quiet },
    log: { fill: quiet },
    lobby: { setName: quiet },
    speakerKind: () => "figure",
  });
  return { session, events, holds, states };
}

const tick = () => new Promise((r) => setTimeout(r, 0));

test("a hello shows its state and reports its seq heard", () => {
  const { session, events, states } = setup();
  session.hello({ me: { id: "c-1", name: "Nina" }, state: { v: 40, seq: 120 }, log: [] });
  assert.equal(states.latest.v, 40);
  assert.equal(states.shown.v, 40);
  assert.equal(events.at(-1), "heard 120");
});

test("beats up to the hello's seq are not played again", () => {
  const { session, events } = setup();
  session.hello({ me: {}, state: { v: 40, seq: 120 }, log: [] });
  session.beat({ seq: 120, kind: "state", state: { v: 40 } });
  assert.ok(!events.includes("play 120"));
});

test("a beat is the latest state on arrival, before it is played", () => {
  const { session, events, holds } = setup();
  session.hello({ me: {}, state: { v: 1, seq: 10 }, log: [] });
  events.length = 0;
  session.beat({ seq: 11, kind: "line", hold: true, state: { v: 2 } });
  session.beat({ seq: 12, kind: "state", state: { v: 3 } });
  assert.deepEqual(events, ["latest v2", "play 11", "latest v3"]);
  holds.get(11).resolve();
});

test("sync, then heard, after each beat, in seq order", async () => {
  const { session, events, holds } = setup();
  session.hello({ me: {}, state: { v: 1, seq: 10 }, log: [] });
  session.beat({ seq: 11, kind: "line", hold: true, state: { v: 2 } });
  session.beat({ seq: 12, kind: "cue", hold: true, state: { v: 3 } });
  events.length = 0;
  holds.get(11).resolve();
  await tick();
  holds.get(12).resolve();
  await tick();
  assert.deepEqual(events, ["sync v2", "heard 11", "play 12", "sync v3", "heard 12"]);
});

test("a beat without a state is still reported heard", () => {
  const { session, events } = setup();
  session.hello({ me: {}, state: { v: 1, seq: 10 }, log: [] });
  session.beat({ seq: 11, kind: "roll" });
  assert.equal(events.at(-1), "heard 11");
});

test("hello resets heard watermark, player, and cutscene on reconnect", async () => {
  const sent = [];
  const calls = [];
  const states = makeStates();
  const heard = makeHeard((seq) => {
    sent.push(seq);
    return Promise.resolve({ ok: true });
  });
  const quiet = () => {};
  const session = makeSession({
    me: { id: null, name: "" },
    states,
    player: { play: quiet, cancel: quiet, reset: () => calls.push("player.reset") },
    heard,
    voice: { stop: quiet },
    subtitles: { clear: quiet },
    cutscene: { sync: quiet, reset: () => calls.push("cutscene.reset") },
    log: { fill: quiet },
    lobby: { setName: quiet },
    speakerKind: () => "figure",
  });
  session.hello({ me: { id: "c-1", name: "Nina" }, state: { v: 10, seq: 120 }, log: [] });
  await tick();
  session.hello({ me: { id: "c-1", name: "" }, state: { v: 1, seq: 0 }, log: [] });
  await tick();
  assert.deepEqual(sent, [120, 0]);
  assert.deepEqual(calls, ["player.reset", "cutscene.reset", "player.reset", "cutscene.reset"]);
});

test("streamHandlers re-posts keptName when hello has empty me.name; a drop shows the offline cover until hello", () => {
  const posted = [];
  const cover = [];
  const events = [];
  const handlers = streamHandlers({
    notes: { hello: () => events.push("notes.hello"), beat: () => events.push("notes.beat") },
    session: { hello: () => events.push("session.hello"), beat: () => events.push("session.beat") },
    post: (route, body) => posted.push([route, body]),
    offline: { down: () => cover.push("down"), up: () => cover.push("up") },
    savedName: () => "Roman",
  });
  handlers.down();
  handlers.down(); // repeated error events while offline: the cover is already up
  assert.deepEqual(cover, ["down"]);
  handlers.hello({ me: { id: "c-1", name: "Already" }, state: { seq: 1 } });
  assert.deepEqual(cover, ["down", "up"], "the server is back: the cover goes and the game goes on");
  assert.deepEqual(posted, []);
  handlers.hello({ me: { id: "c-1", name: "" }, state: { seq: 0 } });
  assert.deepEqual(posted, [["name", { name: "Roman" }]]);
  handlers.down(); // re-armed after reconnect
  assert.equal(cover.filter((c) => c === "down").length, 2);
});

// Owner, 2026-11-22 (a save loaded over a game whose opening still played): another game's first beat drops what
// the old game still had waiting, so none of it plays over the new one.
test("a beat of another game drops what the old game still had waiting", async () => {
  const { session, events } = setup();
  session.hello({ me: {}, state: { v: 1, seq: 10, game: "old" }, log: [] });
  session.beat({ seq: 11, kind: "line", hold: true, state: { v: 2, game: "old" } });
  session.beat({ seq: 12, kind: "line", state: { v: 3, game: "old" } });
  session.beat({ seq: 13, kind: "state", state: { v: 4, game: "new" } });
  await tick();
  assert.ok(events.includes("play 13"), "the new game's beat plays at once");
  assert.ok(!events.includes("play 12"), "the old game's waiting line is dropped");
});

// Owner, 2026-11-22: "it should automatically continue once the server is reconnected". A restart keeps the game
// in play as the newest save and starts at the menu; the host's screen that played it loads it again by itself.
test("after a restart the host's screen loads the game it was playing", () => {
  const posted = [];
  let latest = { phase: "play", game: "g-1", seats: [] };
  const handlers = streamHandlers({
    notes: { hello() {}, beat() {} },
    session: { hello: (data) => (latest = data.state), beat() {} },
    post: (route, body) => posted.push([route, body]),
    offline: { down() {}, up() {} },
    savedName: () => "",
    latest: () => latest,
    isHost: () => true,
  });
  handlers.down();
  handlers.hello({
    me: { id: "host", name: "R" },
    state: { phase: "menu", last_save: { id: "s9", game: "g-1" } },
  });
  assert.deepEqual(posted, [["load", { slot: "s9" }]]);
  handlers.hello({
    me: { id: "host", name: "R" },
    state: { phase: "menu", last_save: { id: "s9", game: "g-1" } },
  });
  assert.equal(posted.length, 1, "only the game this screen was playing, once");
});

// Owner, 2026-11-22 (the old action bar under the new menu): a tab that comes back to a server of another build
// loads the page again, after it asked for the game it was playing, so it never runs old code on a new server.
test("a hello of another build reloads the page, after taking up the game", async () => {
  const posted = [];
  let reloaded = 0;
  let latest = { phase: "play", game: "g-1" };
  const handlers = streamHandlers({
    notes: { hello() {}, beat() {} },
    session: { hello: (data) => (latest = data.state), beat() {} },
    post: async (route, body) => posted.push([route, body]),
    offline: { down() {}, up() {} },
    savedName: () => "",
    latest: () => latest,
    isHost: () => true,
    reload: () => reloaded++,
  });
  handlers.hello({ me: { id: "host" }, build: "1", state: { phase: "play", game: "g-1" } });
  assert.equal(reloaded, 0, "the first hello only learns the build");
  handlers.down();
  handlers.hello({
    me: { id: "host" },
    build: "2",
    state: { phase: "menu", last_save: { id: "s1", game: "g-1" } },
  });
  await new Promise((r) => setTimeout(r, 0));
  assert.deepEqual(posted, [["load", { slot: "s1" }]]);
  assert.equal(reloaded, 1);
});

// ---- the curtain (play/curtain.js; owner, 2026-12-01): a game opens on its first picture, never on the controls
// over an empty screen. The session lowers it on a game's first beat, before the state reaches the screen.
function withCurtain() {
  const base = setup();
  const curtain = {
    down: () => base.events.push("curtain down"),
    rise: () => base.events.push("curtain rise"),
  };
  const quiet = () => {};
  const session = makeSession({
    me: { id: null, name: "" },
    states: base.states,
    player: { play: (beat) => void base.events.push(`play ${beat.seq}`), cancel: quiet },
    heard: { report: quiet },
    voice: { stop: quiet },
    subtitles: { clear: quiet },
    cutscene: { sync: quiet },
    log: { fill: quiet },
    lobby: { setName: quiet },
    speakerKind: () => "figure",
    curtain,
  });
  return { ...base, session };
}

test("a game's first beat lowers the curtain before its state reaches the screen", () => {
  const { session, events } = withCurtain();
  session.hello({ me: {}, state: { v: 1, seq: 4, phase: "lobby", game: "g1" }, log: [] });
  events.length = 0;
  session.beat({ seq: 5, kind: "state", state: { v: 2, phase: "play", game: "g1" } });
  assert.deepEqual(events.slice(0, 3), ["curtain down", "latest v2", "play 5"]);
  session.beat({ seq: 6, kind: "state", state: { v: 3, phase: "play", game: "g1" } });
  assert.equal(events.filter((e) => e === "curtain down").length, 1, "the game's later beats leave it alone");
});

test("another game's first beat (a save loaded in play) lowers the curtain too", () => {
  const { session, events } = withCurtain();
  session.hello({ me: {}, state: { v: 1, seq: 4, phase: "play", game: "g1" }, log: [] });
  events.length = 0;
  session.beat({ seq: 9, kind: "state", state: { v: 2, phase: "play", game: "g2" } });
  assert.equal(events[0], "curtain down");
});

test("a hello shows its state behind the curtain and raises it: the controls come with the board", () => {
  const { session, events } = withCurtain();
  session.hello({ me: {}, state: { v: 7, seq: 30, phase: "play", game: "g1" }, log: [] });
  const down = events.indexOf("curtain down");
  const shown = events.indexOf("sync v7");
  const rise = events.indexOf("curtain rise");
  assert.ok(down >= 0 && down < shown && shown < rise, `${events}`);
});
