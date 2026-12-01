// The seam between the play screen and the 3D board (web/js/board/, written by the board builders). The board is
// a full-window canvas behind the HUD; it shows the SHOWN state only. This module loads the board and the figures
// with a dynamic import, loads a zone when the shown zone changes, syncs the figures after each beat, runs cues,
// marks the speaker, moves the camera (ui/framing.js: it follows my hero's walk and frames whoever acts or speaks
// off the free part of the screen; ui/fight-camera.js: a fight's start and each turn frame all its fighters, and a
// camera the player moved is left alone until the next turn), and turns a click into {cell, figure, x, y} for
// ui/clicks.js, and a right click (a right press that did not move: a right drag turns the camera) into what is
// under the pointer for the game's menu (docs/action-panel.md section 5.2; the pointer's part: ui/board-pointer.js).
// A board that cannot start (a module, the catalog or a zone missing) is an error on screen (onFault),
// never a silent black page; so is one that stops drawing later (ui/board-watch.js), and the screen then loads
// itself again.
//
// The board's interfaces (web/js/board/index.js, web/js/board/figures/index.js):
//   makeBoard(canvas, {onClick(hit, button)}) -> {stage, load(zoneId, world), setOpen(cells), setDoors(cells),
//                         cellAt(px, py), objectAt(px, py), addPick(fn), focus([x, y], ms), zone(), dispose()}
//     hit: {kind, cell, depth, id?} | null; an added picker answers {kind: "figure", id, cell, depth}
//     stage.project(x, y, h) -> {x, y} | null   a ground point (squares) in CSS pixels of the canvas
//   makeFigures(stage, catalog) -> {sync(snapshot) -> Promise, cue(beat) -> Promise, speaking(id | null),
//                         turn(id | null), figureTop(id) -> {x, y} | null, pick(px, py) -> id | null}
//
//   makeBoardView(canvas, {onPick(pick), onMenu({found, x, y})?, isMine(id), kindOf(by), onFault(text),
//                          onZone(zone), aiming()?}) -> view     onMenu: a right click; found: as hoverAt answers
//     (null: nothing there); x, y: the pointer in the window; aiming: an entry is chosen (no walk square)
//     view.start() -> Promise<boolean>   false when the board could not start (onFault was told why)
//     view.show(state), view.cue(beat) -> Promise, view.frame(beat), view.speaking(id | null), view.turn(id | null)
//     view.settled() -> a promise while the board still starts, loads a zone or plays, else null
//     view.exits() -> the shown zone file's exits [{cell, to, zone}]
//     view.hoverAt(px, py) -> {kind, id?, name, hint?} | null   what is under the pointer: a figure or a thing on
//       the ground (figures.hover) first, else a door, a way out or a named object (board.hover), else the ground
//       ({kind: "ground", cell, walkable}: ui/walkable.js); it lights up and the rest goes dark. The walk square
//       on the ground shows only for plain ground a hero can walk to (walkable.js walkSquare; the board's own
//       pointer square is off). hoverAt(null) clears it.
//     view.items: the catalog's items once loaded ({} before)
//     view.area({cells, colour} | null): a cone's or a cube's squares lit (ui/area-preview.js); a spell's attack cue
//       with an `area` flashes it on every screen
//     view.watch(watch | null): what a figure watches, from the middle of its base (board/watch-mark.js)
//     for scripted checks (play/probe.js): view.screenOf(cell, h) -> {x, y} | null, view.figurePoint(id) -> {x, y}
//     | null (the middle of the figure), view.lookFrom(cell, yaw, tilt), view.panTo(cell), view.objectAt(px, py),
//     view.errors() -> [text], view.cameraView() -> {x, y, yaw, tilt, dist}, view.clipOf(id) -> its clip or null,
//     view.square() -> the cell the walk square is drawn on, or null, view.frameFight(how) -> the fight's camera
//     frames its fighters now (ui/board-probes.js)

import { cellOfName, exitsOfZone } from "./cells.js";
import { hoverAt, wireBoardClicks } from "./board-pointer.js";
import { makeSteps } from "./board-steps.js";
import { aimOf, keepMine, makeOpening, openingCell } from "./framing.js";
import { makeFightCamera } from "./fight-camera.js";
import { beatArea } from "./free-area.js";
import { addProbes } from "./board-probes.js";
import { watchBoard } from "./board-watch.js";
import { cueCap, playCue } from "./board-cue.js";
import { showCritters, startCritters } from "./board-critters.js";

const LOAD_CAP_MS = 45000; // a zone load may take this long before the board goes on

async function fetchCatalog() {
  const names = ["figures", "skins", "items"];
  const parts = await Promise.all(names.map((name) => fetch(`/content/catalog/${name}.json`)));
  const missing = names.filter((name, i) => !parts[i].ok);
  if (missing.length) throw new Error(`the catalog has no ${missing.map((n) => `${n}.json`).join(", ")}`);
  const [figures, skins, items] = await Promise.all(parts.map((part) => part.json()));
  return { figures, skins, items };
}

// The board's modules and the catalog, then the board and its figures. Throws with what is missing.
async function startParts(canvas, onClick) {
  const [boardModule, figuresModule, catalog] = await Promise.all([
    import("../board/index.js"),
    import("../board/figures/index.js"),
    fetchCatalog(),
  ]);
  const board = boardModule.makeBoard(canvas, { onClick, hover: false }); // the walk square is hoverAt's
  const figures = figuresModule.makeFigures(board.stage, catalog);
  return { board, figures, items: catalog.items };
}

const heroCells = (state) => (state.figures || []).filter((f) => f.side === "hero").map((f) => f.cell);

// Off the free part of the screen (ui/free-area.js beatArea: the page parts that show now, 40 px in from the sides;
// play-2 finding 12: fighters framed under the strip).
function outside(point, free) {
  if (!point) return true;
  return point.x < free.l || point.y < free.t || point.x > free.r || point.y > free.b;
}

// The figures answer the board's picks: a figure under the pixel wins over the ground and the scenery behind it
// (a covered figure shows as a silhouette, so it can be clicked too), but not over a thing lying at its feet that
// wins the pointer (board/figures/pointed.js: play-2 finding 21, play-3 slice step 12 and hand).
function figurePicker(figures, cellOf) {
  return (px, py) => {
    if (figures.itemHit(px, py)?.wins) return null; // the thing at its feet wins
    const id = figures.pick(px, py);
    const cell = id ? cellOf(id) : null;
    return cell ? { kind: "figure", id, cell, depth: -Infinity } : null;
  };
}

// A thing lying on the ground answers the board's picks too, a hair nearer than the ground it lies on.
function itemPicker(figures) {
  return (px, py) => {
    const hit = figures.itemHit(px, py);
    return hit ? { ...hit, depth: (hit.depth ?? 0) - 0.05 } : null;
  };
}

function middleOfFigure(live, id) {
  const cell = live.cellOf(id);
  const n = live.figures?.standOf(id)?.n || 1;
  return cell ? [cell[0] + n / 2, cell[1] + n / 2] : null;
}

function deferred() {
  let resolve;
  const promise = new Promise((r) => (resolve = r));
  return { promise, resolve };
}

// The camera, against `live` ({board, figures, cellOf, canvas}): look at an aim of ui/framing.js.
function look(live, aim) {
  if (!aim || !live.board) return;
  const cell = aim.cell || live.cellOf(aim.who);
  if (!cell) return;
  if (aim.always) {
    live.board.focus(cell, aim.ms);
    return;
  }
  const free = beatArea(document, live.canvas); // measured once a beat
  const off = (aim.both || [aim.who]).some((who) =>
    offScreen(live, who, who ? live.cellOf(who) : cell, free),
  );
  if (off) live.board.focus(cell, aim.ms);
}

// A figure whose head or feet are off the clear part of the screen; a bare square (no figure) is always looked at.
function offScreen(live, who, cell, free) {
  if (!who) return true;
  if (!cell) return false;
  const spot = live.board.stage.project(cell[0] + 0.5, cell[1] + 0.5, 0);
  return outside(live.figures.figureTop(who), free) || outside(spot, free);
}

// Load the shown zone; a zone that cannot load is a fault on screen. The camera opens on my hero (a player with
// none: on the party).
async function loadZone(live, state, { isMine, onFault, onZone }) {
  let loaded = null;
  try {
    loaded = await live.board.load(state.zone, state.world); // the zone of the chosen campaign's world
  } catch (error) {
    onFault(`The zone "${state.zone}" could not load: ${error.message}`);
    throw error;
  }
  if (!loaded) return; // another zone was asked for meanwhile
  const cell = openingCell(state, isMine);
  if (cell) live.board.focus(cell, 0);
  onZone(loaded);
}

// A new game opens on my hero (the party) once, after its zone and figures stand on the board.
function openGame(live, opening, state, isMine) {
  const cell = live.board ? opening.cellFor(state, isMine) : null;
  if (cell) live.board.focus(cell, 0);
}

// A cue on the board, in its turn: the walk's sight first (revealAhead), then the cue itself.
function cueStep(live, steps, beat) {
  if (beat.state) live.taken = beat.state;
  return steps.run(() => {
    revealAhead(live, beat);
    return playCue(live, beat);
  }, cueCap(beat));
}

// A walk shows what is seen from where it stops as it sets out, not once it arrives (owner, 2026-11-22: "I might
// walk into a trap and only see it when I reach it"); the walk stops where a hostile first comes into sight
// (game/rules/watch.py spot_at), so nothing past that shows early.
function revealAhead(live, beat) {
  const fog = beat.cue === "walk" && beat.state && beat.state.map && beat.state.map.fog;
  if (fog && live.board && typeof live.board.setFog === "function") live.board.setFog(fog);
}

// The board's fog of war (board.setFog, the board builder's: a board without it shows no fog), and my heroes' rings.
function syncStep(live, state, isMine) {
  const doors = (state.map && state.map.doors_open) || [];
  live.board.setDoors(doors.map(cellOfName).filter(Boolean));
  live.board.setOpen(heroCells(state));
  if (typeof live.board.setFog === "function") live.board.setFog((state.map && state.map.fog) || null);
  showCritters(live, state);
  live.figures.mine?.((state.figures || []).filter((f) => isMine(f.id)).map((f) => f.id));
  if (state !== live.taken) return live.figures.sync(state); // a cue beat's state: the cue took it already
  return undefined;
}

// The camera's part of the view: view.frame(beat) and view.turn(id). Returns the fight's camera (ui/fight-camera.js).
function addCamera(view, live, steps, { isMine, kindOf }) {
  const fightCamera = makeFightCamera(live);
  let turnOf = null;

  // A fight's turn cue is the fight's camera's (framing.js aims no turn cue): it frames when the cue's state is shown
  // (showTurn), once the turn bar of that turn is painted, never on the cue itself, which plays under the bar of the
  // turn before (after-slice critic finding 1). A camera the player moved in this turn is left alone (held).
  view.frame = (beat) => {
    const aim = aimOf(beat, { isMine, kindOf, held: fightCamera.held() });
    look(live, keepMine(aim, turnOf, isMine, live.cellOf));
  };

  // A fight's turn frames all the fighters once its state stands on the board (a step: after a zone load, which
  // opens the camera, and the sync) and the screen has painted that turn's bar (play/screen.js shown); a snapshot
  // with no fight ends the fight's camera.
  function showTurn(id) {
    live.figures.turn(id);
    const state = live.shown;
    steps.run(() => fightCamera.turn(state));
    turnOf = id;
  }

  // Before the board is up (a reload in a fight) the turn waits for it, after the zone and the figures: play-1
  // lost the current fighter's ring on a reloaded screen, and its camera opened on the hero, not the fight.
  view.turn = (id) => (live.figures ? showTurn(id) : steps.run(() => live.figures && showTurn(id)));
  view.yaw = () => (live.board ? live.board.view().yaw : 0); // the compass (ui/compass.js)
  view.zone = () => (live.board ? live.board.zone() : null); // the minimap (ui/minimap.js)
  return fightCamera;
}

export function makeBoardView(canvas, opts) {
  const { isMine, onFault } = opts;
  const live = { board: null, figures: null, shown: null, taken: null, canvas, aiming: opts.aiming };
  let zone = null; // the zone last asked for
  const opening = makeOpening(); // a new game in the same zone opens on its heroes too
  const ready = deferred();
  const steps = makeSteps(ready.promise);
  const view = { items: {} };

  live.cellOf = (id) => ((live.shown && live.shown.figures) || []).find((f) => f.id === id)?.cell || null;
  const clicked = wireBoardClicks(live, canvas, opts);

  let active = true;

  function syncActive() {
    if (!live.board?.stage) return;
    if (active) live.board.stage.start();
    else live.board.stage.stop();
  }

  view.setActive = (on) => {
    active = Boolean(on);
    syncActive();
  };

  view.start = async () => {
    try {
      const parts = await startParts(canvas, clicked);
      Object.assign(live, { board: parts.board, figures: parts.figures });
      view.items = parts.items;
      live.board.addPick(figurePicker(live.figures, live.cellOf));
      live.board.addPick(itemPicker(live.figures));
      await startCritters(live);
      watchBoard(live, canvas, onFault);
      syncActive();
      ready.resolve(true);
      return true;
    } catch (error) {
      console.error("The 3D board could not start.", error);
      onFault(`The 3D board could not start: ${error.message}`);
      ready.resolve(false);
      return false;
    }
  };

  view.show = (state) => {
    live.shown = state;
    if (state.zone !== zone) steps.run(() => loadZone(live, state, opts), LOAD_CAP_MS);
    zone = state.zone;
    const synced = steps.run(() => syncStep(live, state, isMine));
    steps.run(() => openGame(live, opening, state, isMine));
    return synced;
  };

  view.cue = (beat) => cueStep(live, steps, beat);

  view.settled = steps.settled;
  view.speaking = (id) => live.figures && live.figures.speaking(id);
  view.thinking = (id) => live.figures && live.figures.thinking(id); // the typing dots (ui/thinking.js)

  view.exits = () => (live.board ? exitsOfZone(live.board.zone()) : []);
  view.hoverAt = (px, py) => hoverAt(live, px, py);
  view.area = (shown) => live.board && live.board.setArea(shown ? shown.cells : null, shown?.colour);
  view.watch = (watch) => live.board && live.board.setWatch(watch, watch && middleOfFigure(live, watch.id));
  addProbes(view, live, addCamera(view, live, steps, opts));
  return view;
}
