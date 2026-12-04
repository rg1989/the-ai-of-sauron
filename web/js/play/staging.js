// Where a beat plays, by the curtain (play/curtain.js): the order of the screen's pictures. The player
// (play/player.js) plays one beat; this decides what stands between that beat and the board.
//   - A scene's on beat lowers the curtain and opens the painting at once, whatever the board does. Its off beat
//     keeps the painting until the curtain has risen (the board stands behind it). An off beat whose next beat to
//     show is another scene's on plays nothing: that painting takes over, with no board in between.
//   - Under a scene's painting nothing waits for the board, and a cue is not played on it (its state stands there
//     when the curtain rises): only what the cue shows off the board is shown (offBoard).
//   - With the curtain up, a beat waits while the board is busy with the one before. When the next beat to show is
//     a scene's on, the curtain goes down as this beat ends, before its state reaches the board: a travel into a
//     zone with an arrival scene does not load that zone only to cover it.
//   - A game's first beats find the curtain down with no painting (play/session.js): a state beat plays at once,
//     and the curtain rises before the first beat that shows something. `drained` raises it after a reply that
//     showed nothing (a loaded game).
//
//   makeStaging({cutscene, curtain?, board, playNow(beat), offBoard(beat), isLive(beat)}) -> {play(beat, ahead?),
//     drained()}
//     ahead() -> the beats that wait behind this one at that moment (play/timeline.js)
//     isLive(beat): it is still the beat the timeline plays (a beat given up on never starts late)

const NO_CURTAIN = { down() {}, isDown: () => false, rise: () => Promise.resolve() };
const NOTHING_AHEAD = () => [];

// The next thing this screen would show is a scene's painting (state beats between show nothing).
function sceneFollows(waiting) {
  const next = waiting.find((beat) => beat.kind !== "state");
  return Boolean(next && next.kind === "cutscene" && next.on);
}

// Run `after` when the beat has played: at once for a beat that holds nothing.
function afterBeat(held, after) {
  if (!held || typeof held.then !== "function") {
    after();
    return held;
  }
  return held.then((value) => {
    after();
    return value;
  });
}

export function makeStaging({ cutscene, curtain = NO_CURTAIN, board, playNow, offBoard, isLive }) {
  const painted = () => Boolean(cutscene.active?.());

  function scene(beat, ahead) {
    if (beat.on) {
      curtain.down();
      return cutscene.open(beat);
    }
    if (sceneFollows(ahead())) return undefined;
    return cutscene.close({ until: () => curtain.rise() });
  }

  function covered(beat) {
    if (beat.kind !== "cue") return playNow(beat);
    offBoard(beat);
    return undefined;
  }

  // The board shows the beat before this one first (a zone still loading, figures still syncing).
  function whenSettled(beat) {
    const busy = board.settled();
    if (!busy) return playNow(beat);
    return busy.then(() => (isLive(beat) ? playNow(beat) : undefined));
  }

  function play(beat, ahead = NOTHING_AHEAD) {
    if (beat.kind === "cutscene") return scene(beat, ahead);
    if (painted()) return covered(beat);
    if (!curtain.isDown()) return afterBeat(whenSettled(beat), () => sceneFollows(ahead()) && curtain.down());
    if (beat.kind === "state") return playNow(beat); // nothing waits for a board that is not there
    return curtain.rise().then(() => (isLive(beat) ? whenSettled(beat) : undefined));
  }

  function drained() {
    if (curtain.isDown() && !painted()) curtain.rise();
  }

  return { play, drained };
}
