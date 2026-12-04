// The screen's side of the stream: a hello (a screen that connects or reconnects) and the beats after it. A hello
// shows its state at once, drops every beat up to its seq, and reports that seq heard: the hello's state already
// shows those beats, and the floor may be waiting for this player's screen to reach the reply's last one. Each beat
// is taken as the latest state at once, then played in turn (play/timeline.js); once played, its state is shown
// (the board syncs it) and its seq reported heard.
//
// The curtain (play/curtain.js) goes down on a game's first beat, before its state reaches the screen: nothing of
// the board loads and no control shows until the game's first picture. A hello shows its state behind the curtain
// and raises it at once: the controls come with the board, not before it.
//
//   makeSession({me, states, player, heard, voice, subtitles, cutscene, log, lobby, speakerKind, curtain?})
//     -> {hello(data), beat(data), timeline}
//     me: {id, name}, filled from the hello; heard: net/heard.js; player: play/player.js

import { createTimeline } from "./timeline.js";

const WORKING = new Set(["dm", "turn", "cutscene"]); // the floor of a job still running: more of its beats may come

// The reply is over when nothing waits to play here and no job is still running (its beats came whole).
function replyOver(timeline, state) {
  const floor = state && state.floor;
  return !timeline.waiting() && !(floor && WORKING.has(floor.busy));
}

const NO_CURTAIN = { down() {}, rise() {} };

// This state is the first of a game on this screen: play after the lobby or the menu, or another game's.
function begins(before, state) {
  if (!state || state.phase !== "play") return false;
  if (!before || before.phase !== "play") return true;
  return Boolean(before.game && state.game && before.game !== state.game);
}

export function makeSession(deps) {
  const { me, states, player, heard, voice, subtitles, cutscene, log, lobby, speakerKind } = deps;
  const curtain = deps.curtain || NO_CURTAIN;

  const timeline = createTimeline({
    play: player.play,
    cancel: player.cancel,
    done(beat) {
      if (beat.state) states.show(beat.state);
      heard.report(beat.seq);
      if (player.drained && replyOver(timeline, states.latest)) player.drained();
    },
  });

  function hello(data) {
    Object.assign(me, data.me || {});
    lobby.setName(me.name || "");
    timeline.reset(data.state.seq);
    player.reset?.();
    voice.stop();
    subtitles.clear();
    curtain.down(); // the state shows behind the curtain
    states.reset(data.state);
    cutscene.reset?.();
    cutscene.sync(data.state);
    log.fill(data.log || [], speakerKind);
    heard.reset?.();
    heard.report(data.state.seq);
    curtain.rise(); // the board takes it now; the controls come back when it stands
  }

  // Another game's first beat (a save loaded, a new adventure): what the old game still had waiting is dropped, its
  // voice and its words stop, so none of it plays over the new game (owner, 2026-11-22).
  function beat(data) {
    const before = states.latest;
    const was = before && before.game;
    if (begins(before, data.state)) curtain.down(); // a game's first beat: nothing shows before its first picture
    if (data.state) states.take(data.state);
    if (data.state && was && data.state.game && data.state.game !== was && typeof data.seq === "number") {
      timeline.reset(data.seq - 1);
      voice.stop();
      subtitles.clear();
      cutscene.reset?.();
    }
    timeline.push(data);
  }

  return { hello, beat, timeline };
}

// A restart keeps the game in play as the newest save and starts at the menu (game/table/table.py); the host's screen
// that was playing that game loads it again by itself (owner, 2026-11-22: "it should automatically continue").
function takeUpAfterRestart(was, data, { post, isHost }) {
  const state = data && data.state;
  const last = state && state.last_save;
  if (!was || was.phase !== "play" || !state || state.phase !== "menu" || !last || last.game !== was.game)
    return;
  if (isHost(state, data.me && data.me.id)) return post("load", { slot: last.id });
}

export function streamHandlers(deps) {
  const { notes, session, post, offline, savedName } = deps;
  const latest = deps.latest || (() => null);
  const isHost = deps.isHost || (() => false);
  const reload = deps.reload || (() => globalThis.location && location.reload());
  let dropped = false;
  let build = null; // the server's build this page runs against (game/server/sse.py BUILD)
  return {
    hello(data) {
      const was = dropped ? latest() : null;
      dropped = false;
      offline.up(); // the server is back: the cover goes and the game goes on from the hello's state
      const keep = savedName?.();
      if (keep && !(data?.me && data.me.name)) post("name", { name: keep });
      const newer = Boolean(build && data.build && data.build !== build);
      build = data.build || build;
      notes.hello(data);
      session.hello(data);
      const taking = takeUpAfterRestart(was, data, { post, isHost });
      if (newer) Promise.resolve(taking).finally(reload); // the new page, never the old code on the new server
    },
    beat(data) {
      notes.beat(data);
      session.beat(data);
    },
    down() {
      if (dropped) return;
      dropped = true;
      offline.down(); // the cover over the lost connection (ui/offline.js)
    },
  };
}
