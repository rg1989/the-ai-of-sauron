// The board's watchdog, pure (play-2 finding 1: the host's board went black after the Underburrow loaded, with no
// fault on screen, for a whole cutscene and fight; a reload drew it fine). Ticked about once a second, it tells
// once (onStuck) when the board has drawn no frame for STOPPED_MS while the page is shown ("stopped": its frame
// loop failed), when the browser took its drawing context ("lost"), or when the camera holds a value that is not a
// number ("camera": it draws nothing but black). A board that is not meant to draw (a hidden page, a menu over the
// game, the curtain down) is never stuck.
//
//   makeBoardWatch({frame() -> count, view() -> {x, y, yaw, tilt, dist} | null, visible() -> bool, onStuck(why)})
//     -> {tick(ms), lost()}
//   watchBoard(live, canvas, onFault)   (not pure) the watch on a started board ({board}): a stuck board is said on
//     screen and the page loads itself again (the play state comes back with the stream's hello), at most once in
//     RELOAD_GAP_MS so a board that sticks at once never loops

const STOPPED_MS = 6000;
const KEYS = ["x", "y", "yaw", "tilt", "dist"];
const RELOAD_GAP_MS = 120000;
const STUCK = {
  stopped: "The board stopped drawing.",
  lost: "The browser took the board's drawing away.",
  camera: "The board's camera lost its place.",
};

export function makeBoardWatch({ frame, view, visible, onStuck }) {
  let last = null;
  let still = 0;
  let told = false;

  function tell(why) {
    if (told) return;
    told = true;
    onStuck(why);
  }

  function tick(ms) {
    const now = frame();
    const camera = view();
    if (camera && KEYS.some((key) => !Number.isFinite(camera[key]))) return tell("camera");
    if (!visible() || now !== last) {
      still = 0;
      last = now;
      return undefined;
    }
    still += ms;
    if (still >= STOPPED_MS) tell("stopped");
    return undefined;
  }

  return { tick, lost: () => tell("lost") };
}

function storage() {
  try {
    return sessionStorage;
  } catch {
    return null;
  }
}

function onStuck(why, onFault) {
  const kept = storage();
  const last = Number(kept?.getItem("board-reloaded") || 0);
  const again = Date.now() - last > RELOAD_GAP_MS;
  console.error(`board: stuck (${why})`);
  onFault(`${STUCK[why]} ${again ? "Loading the screen again..." : "Reload the page."}`);
  if (!again) return;
  kept?.setItem("board-reloaded", String(Date.now()));
  setTimeout(() => location.reload(), 1500);
}

// The board is meant to draw now: the page is shown, the play view is up and the curtain is not down (under the
// curtain the board is held still on purpose: play/curtain.js).
export function boardVisible(doc = document) {
  if (doc.visibilityState !== "visible") return false;
  const view = doc.body?.dataset?.view;
  if (view && view !== "play") return false;
  if (doc.body?.classList?.contains("curtain")) return false;
  return true;
}

export function watchBoard(live, canvas, onFault) {
  const watch = makeBoardWatch({
    frame: () => live.board.stage.renderer?.info?.render?.frame ?? 0,
    view: () => (typeof live.board.view === "function" ? live.board.view() : null),
    visible: boardVisible,
    onStuck: (why) => onStuck(why, onFault),
  });
  canvas.addEventListener("webglcontextlost", () => watch.lost());
  setInterval(() => watch.tick(1000), 1000);
}
