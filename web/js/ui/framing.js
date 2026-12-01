// Where the camera looks while a beat plays, pure: what happens is shown. My hero's walk is followed to its end;
// any other actor (a figure that speaks, who rolls, a cue's figure) is framed when it is off screen. A player's own
// words, the narrator and ambient life (a cue with `ambient`: docs/decisions.md 2a) never move the camera. ui/board-view.js applies the aim.
//
//   aimOf(beat, {isMine(id), kindOf(by), held}) -> null | {who, cell, ms, always}
//     held    true: the player moved the camera in this fight's turn (ui/fight-camera.js held), so no beat aims
//     who     the figure to frame (its cell in the shown state), or null
//     cell    the square to look at instead (a walk's end), or null
//     ms      how long the camera glides there
//     always  true: look there even when it is on screen (my own walk)
//   keepMine(aim, current, isMine, cellOf) -> aim   on my own turn (current is mine) another figure's aim keeps my
//     hero in the frame: {who: null, cell: the middle of the two, both: [mine, theirs]} when they are within
//     BOTH_SQUARES, else my hero (play-3 finding 6: my hero off screen while the camera stayed on a creature)
//   openingCell(state, isMine) -> [x, y] | null   where a new zone opens: my hero, else the first hero at the table
//     (a guest watching a solo game sees the party), else null
//   makeOpening() -> {cellFor(state, isMine) -> [x, y] | null}   where a new game opens, once a game: a new game in
//     the same zone loads no zone, so without it the camera stayed where the old game left it (menu critic: the
//     opening narration over an empty street, the heroes at the top edge under the zone's name)
// A fight's start and each of its turns are ui/fight-camera.js's: every fighter on the free part of the screen (play-1
// finding 14: the second thief was on neither screen; after-slice: a hero under the top bar until its own turn), so
// a turn cue (sent only in a fight) does not aim.

const BOTH_SQUARES = 10; // two figures this far apart still fit on one screen
const STEP_MS = 260; // the camera's glide per square of a walk
const SPEAKER_MS = 700;
const ACTION_MS = 500;
const MOVES = new Set(["walk", "flee"]);
const ACTS = new Set([
  "attack",
  "hit",
  "miss",
  "drop",
  "burst",
  "slain",
  "rested",
  "fade",
  "pick_up",
  "give",
  "emote",
  "spawn",
]);

function aimAt(who, ms) {
  return who ? { who, cell: null, ms, always: false } : null;
}

// Who walks in a walk beat: its one figure, or several together (beat.moves). A figure that walks out of the
// party's sight (not in the beat's state) is not followed into the dark.
function movesIn(beat) {
  const all = Array.isArray(beat.moves) ? beat.moves : [{ who: beat.who, path: beat.path }];
  const seen = beat.state ? new Set((beat.state.figures || []).map((f) => f.id)) : null;
  return all.map((m) => ({ who: m.who, path: m.path || [] })).filter((m) => !seen || seen.has(m.who));
}

// My hero's walk if it is one of them, else the longest.
function moveOf(beat, isMine) {
  const moves = movesIn(beat);
  if (!moves.length) return null;
  const longest = moves.reduce((a, b) => (b.path.length > a.path.length ? b : a), moves[0]);
  return moves.find((m) => isMine(m.who)) || longest;
}

function moveAim(beat, isMine) {
  const move = moveOf(beat, isMine);
  if (!move) return null;
  const { who, path } = move;
  if (!path.length) return aimAt(who, ACTION_MS);
  const end = path[path.length - 1];
  return { who, cell: end, ms: path.length * STEP_MS, always: isMine(who) };
}

export function aimOf(beat, { isMine, kindOf, held = false }) {
  if (held) return null;
  if (beat.kind === "line") return kindOf(beat.by) === "figure" ? aimAt(beat.by, SPEAKER_MS) : null;
  if (beat.kind === "roll") return aimAt(beat.who, ACTION_MS);
  if (beat.kind !== "cue" || beat.ambient) return null;
  if (MOVES.has(beat.cue)) return moveAim(beat, isMine);
  if (ACTS.has(beat.cue)) return aimAt(beat.who, ACTION_MS);
  return null;
}

export function keepMine(aim, current, isMine, cellOf) {
  if (!aim || !current || !isMine(current) || aim.who === current || aim.always) return aim;
  const mine = cellOf(current);
  const there = aim.cell || cellOf(aim.who);
  if (!mine || !there) return aim;
  const apart = Math.max(Math.abs(mine[0] - there[0]), Math.abs(mine[1] - there[1]));
  if (apart > BOTH_SQUARES) return aimAt(current, aim.ms);
  const mid = [Math.round((mine[0] + there[0]) / 2), Math.round((mine[1] + there[1]) / 2)];
  return { who: null, cell: mid, ms: aim.ms, always: false, both: [current, aim.who].filter(Boolean) };
}

export function openingCell(state, isMine) {
  const figures = state.figures || [];
  const mine = figures.find((f) => isMine(f.id));
  if (mine) return mine.cell;
  const heroes = new Set((state.seats || []).map((s) => s.hero));
  const hero = figures.find((f) => heroes.has(f.id));
  return hero ? hero.cell : null;
}

export function makeOpening() {
  let framed = null; // the game whose opening the camera framed
  return {
    cellFor(state, isMine) {
      if (!state.game || state.game === framed) return null;
      const cell = openingCell(state, isMine);
      if (cell) framed = state.game; // a game with no hero on the board yet is framed when one stands there
      return cell;
    },
  };
}
