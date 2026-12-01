// The script of web/dev/sight.html: the real board view and the play screen's hover wiring (ui/board-hover.js) on a
// fixed snapshot, with a fake GET /api/watch (fixtures/sight-server.js), the party cards, and a handle for scripted
// screenshots (window.sightDev).

import { makeBoardView } from "../js/ui/board-view.js";
import { wireBoardHover } from "../js/ui/board-hover.js";
import { renderParty } from "../js/ui/party.js";
import { partyCards } from "../js/ui/seats.js";
import { sightState, watchOf } from "./fixtures/sight-server.js";

const ZONE = "/content/worlds/dappled-downs/zones/thimblewick.json";
const byId = (id) => document.getElementById(id);
const canvas = byId("board");
const note = byId("devNote");
const query = new URLSearchParams(location.search);
const state = sightState(query.get("sneak") === "1");
const asked = [];
let zone = null;

function fault(text) {
  note.className = "error";
  note.textContent = text;
  window.sightDev.error = text;
}

const view = makeBoardView(canvas, {
  onPick: () => {},
  isMine: (id) => id === "roman",
  kindOf: () => "figure",
  onFault: fault,
  onZone: () => {},
});

// The fake server's answer, a little late as a real one would be.
async function get(url) {
  asked.push(url);
  const id = new URL(url, location.href).searchParams.get("id");
  await new Promise((done) => setTimeout(done, 60));
  return watchOf(zone, state, id);
}

wireBoardHover({
  canvas,
  tip: byId("hoverTip"),
  boardView: view,
  latest: () => state,
  seat: () => 1,
  chosenAttack: () => null,
  get,
});

function paintParty() {
  renderParty(byId("party"), partyCards(state, "dev"), (id) => id);
}

// The pointer onto a figure's middle (a pointermove on the board, as a mouse would send it).
function point(id, shiftKey = false) {
  const at = view.figurePoint(id);
  if (!at) return false;
  const box = canvas.getBoundingClientRect();
  const clientX = box.left + at.x;
  const clientY = box.top + at.y;
  canvas.dispatchEvent(new PointerEvent("pointermove", { clientX, clientY, shiftKey, bubbles: true }));
  return { x: clientX, y: clientY };
}

function shift(down) {
  window.dispatchEvent(new KeyboardEvent(down ? "keydown" : "keyup", { key: "Shift", bubbles: true }));
  return down;
}

window.sightDev = {
  ready: false,
  error: null,
  asked,
  point,
  shift,
  leave: () => canvas.dispatchEvent(new PointerEvent("pointerleave")),
  look: (cell, yaw = 0, tilt = 50) => view.lookFrom(cell, yaw, tilt),
  zoom(ticks) {
    const box = canvas.getBoundingClientRect();
    const at = { clientX: box.left + box.width / 2, clientY: box.top + box.height / 2, bubbles: true };
    for (let i = 0; i < Math.abs(ticks); i += 1) {
      canvas.dispatchEvent(new WheelEvent("wheel", { ...at, deltaY: Math.sign(ticks) * 100 }));
    }
    return view.cameraView();
  },
  sneak(on) {
    state.figures.find((f) => f.id === "roman").sneaking = on;
    state.v += 1;
    paintParty();
    return on;
  },
  watchOf: (id) => watchOf(zone, state, id),
  // Roman walks 4 squares east and back as a walk cue (sneak: the slower walk); resolves with the ms it took.
  async walk(sneak) {
    const roman = state.figures.find((f) => f.id === "roman");
    const [x, y] = roman.cell;
    const there = [1, 2, 3, 4].map((i) => [x + i, y]);
    const began = performance.now();
    for (const path of [
      there,
      [...there]
        .reverse()
        .slice(1)
        .concat([[x, y]]),
    ]) {
      roman.cell = path.at(-1);
      state.v += 1;
      await view.cue({ kind: "cue", cue: "walk", who: "roman", path, sneak, state: structuredClone(state) });
    }
    return Math.round(performance.now() - began);
  },
};

async function start() {
  zone = await (await fetch(ZONE)).json();
  if (!(await view.start())) return;
  view.show(state);
  await view.settled();
  paintParty();
  view.lookFrom([27, 18], 0, 55);
  note.textContent = "Hold Shift with the pointer on a foe (Nib, Gorp)";
  window.sightDev.ready = true;
}

start().catch((error) => fault(`The page did not start: ${error.message}`));
