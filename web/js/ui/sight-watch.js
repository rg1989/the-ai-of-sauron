// What a figure watches, on the page (docs/sight-and-sneak.md section 5): while Shift is held and the pointer is on
// a figure that is not a hero, the board tints the squares of its watch as the server answers GET /api/watch?id=
// (`sees` pale yellow, `sneak` stronger yellow, `walks` red: board/watch-mark.js). The answer is asked once per
// figure and snapshot version `v` and kept; letting go of Shift or leaving the figure takes the tint away (it
// fades). An answer that comes after the press is over is not shown. The page never computes a shape: a refusal
// ("Not in sight.") shows nothing.
//
//   makeSightWatch({get(url) -> Promise<watch | null>, show(watch | null), latest() -> snapshot})
//     -> {point(found) -> found, shift(down), held() -> bool, refresh()}
//     point: what is under the pointer now (ui/board-view.js hoverAt), handed back as it came; shift: Shift held
//     or let go; refresh: look again (a new snapshot)
//   watchUrl(id) -> "/api/watch?id=<id>"
//   watchable(found, state) -> true for a figure of the snapshot that is not a hero
//   wireSightKeys(target, watch)   (not pure) the window's Shift: held (not while typing in a field), let go, and
//     the window losing the focus lets go

export function watchUrl(id) {
  return `/api/watch?id=${encodeURIComponent(id)}`;
}

export function watchable(found, state) {
  if (!found || found.kind !== "figure" || !state) return false;
  const figure = (state.figures || []).find((f) => f.id === found.id);
  return Boolean(figure && figure.side !== "hero");
}

export function makeSightWatch({ get, show, latest }) {
  let held = false;
  let id = null; // the watchable figure under the pointer, or null
  const kept = new Map(); // "<id>@<v>" -> watch | null (asked and answered)
  const asking = new Set(); // "<id>@<v>" asked, not answered yet
  let shown; // what show() was last given (undefined: nothing yet)

  function tell(watch) {
    if (watch === shown) return;
    shown = watch;
    show(watch);
  }

  let version = null; // the snapshot version the kept answers are of: a new one forgets them

  function keyNow() {
    const state = latest();
    const v = state ? state.v : null;
    if (v !== version) kept.clear();
    version = v;
    return held && id ? `${id}@${v}` : null;
  }

  async function ask(key, who) {
    asking.add(key);
    let answer = null;
    try {
      answer = (await get(watchUrl(who))) || null;
    } catch {
      answer = null;
    }
    asking.delete(key);
    kept.set(key, answer);
    if (keyNow() === key) tell(answer);
  }

  function look() {
    const key = keyNow();
    if (!key) return tell(null);
    if (kept.has(key)) return tell(kept.get(key));
    tell(null);
    if (!asking.has(key)) ask(key, id);
    return undefined;
  }

  return {
    point(found) {
      id = watchable(found, latest()) ? found.id : null;
      look();
      return found;
    },
    shift(down) {
      held = Boolean(down);
      look();
    },
    held: () => held,
    refresh: look,
  };
}

function typing(target) {
  if (!target || !target.tagName) return false;
  return ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName) || Boolean(target.isContentEditable);
}

export function wireSightKeys(target, watch) {
  target.addEventListener("keydown", (event) => {
    if (event.key === "Shift" && !typing(event.target)) watch.shift(true);
  });
  target.addEventListener("keyup", (event) => {
    if (event.key === "Shift") watch.shift(false);
  });
  target.addEventListener("blur", () => watch.shift(false));
}
