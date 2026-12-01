// The turn reel (top centre, only in a fight), like a film running past a fixed frame. The owner, 2026-11-17: "I
// don't need round numbers. Simply show the order of the turns each circle with character portrait should be
// connected with a straight line of the next one and ... the indicator that shows who is playing now should not move
// instead the portraits would move one step to the left each time a turn is made ... the character whose turn it was
// before ... grayed out and we show up to two steps prior ... half transparent, a bit more transparent ... and then
// disappears ... show the full round from the current turn location ... and another two after ... more and more
// transparent ... centered properly." And: a skill may throw a foe further down the queue, so the queue is read anew
// from the snapshot (fight.order) at every turn; the left side shows who really acted, which this screen remembers.
//
// A face is a hero's portrait, else the old game's painted face of the figure's model (art/faces/<model>.jpg): a
// picture on the HUD, never on the board. All faces one size; the current one sits under the fixed gold frame with
// its name; any face shows its name on hover.
//
//   reelOf(strip, pastIds) -> {past: [slot | null], current, future: [slot]}   slot: {entry, fade}; past is as
//     long as future (null: a grey empty circle), so the frame sits in the middle of a balanced reel
//     strip: ui/turns.js turnView(...).strip; pastIds: the last two currents, oldest first
//   rememberTurn(memory, fight, round, current) -> memory {fight, round, ids, moved, last}
//   faceOf(entry) -> url | null
//   makeInitiative(root) -> render(turnView | null)

import { make, clear } from "./dom.js";
import { portraitOf } from "./seats.js";

const STEP = 58; // px from one face's centre to the next (the face and its line): --step in initiative.css
const PAST = 2; // faces kept at the left
const AFTER = 2; // faces of the round after the full one

export function faceOf(entry) {
  if (entry.hero) return entry.portrait || portraitOf(entry.id);
  return entry.model ? `/art/faces/${entry.model}.jpg` : null;
}

export function reelOf(strip, pastIds) {
  const current = strip.find((entry) => entry.current) || strip[0];
  const at = strip.indexOf(current);
  const ahead = [...strip.slice(at + 1), ...strip.slice(0, at + 1)].filter((entry) => !entry.gone);
  const round = ahead.length - 1; // everyone else once; then the round after begins with the current one again
  const future = [];
  for (let i = 0; i < round + AFTER && ahead.length; i++) {
    future.push({ entry: ahead[i % ahead.length], fade: Math.max(0, i - round + 1) });
  }
  const byId = (id) => strip.find((entry) => entry.id === id);
  const kept = pastIds.slice(-PAST).map((id) => byId(id) || null);
  const last = [...Array(PAST - kept.length).fill(null), ...kept].map((entry, i) =>
    entry ? { entry, fade: PAST - i } : null,
  );
  // the left as long as the right (the right always holds at least PAST): grey empty circles fill it
  const past = [...Array(Math.max(0, future.length - PAST)).fill(null), ...last];
  return { past, current, future };
}

// The last two who had the turn, added only when the turn moved on (another current or another round); a new fight
// (other fighters, or the round going back) forgets them.
export function rememberTurn(memory, fight, round, current) {
  if (memory.fight !== fight || round < memory.round) {
    return { fight, round, ids: [], moved: false, last: current };
  }
  if (memory.round === round && memory.last === current) return { ...memory, moved: false };
  const ids = [...memory.ids, memory.last].slice(-PAST);
  return { fight, round, ids, moved: true, last: current };
}

// ponytail: a figure with no painted face (Forewoman Gilda today) shows its first letter on the disc.
function faceNode(entry) {
  const url = faceOf(entry);
  const letter = make("span", { className: "letter", text: entry.name.charAt(0) });
  if (!url) return make("span", { className: "disc noface" }, [letter]);
  const img = make("img", { attrs: { src: url, alt: "", draggable: "false" } });
  const disc = make("span", { className: "disc" }, [img, letter]);
  img.addEventListener("error", () => disc.classList.add("noface"));
  return disc;
}

function slotNode(slot, kind) {
  if (!slot)
    return make("span", { className: "slot ghost" }, [
      make("i", { className: "line" }),
      make("span", { className: "disc" }),
    ]);
  const { entry, fade } = slot;
  const node = make("span", {
    className: `slot ${kind} fade-${fade} side-${entry.side}`,
    attrs: { "aria-label": entry.name, "data-name": entry.name },
  });
  for (const flag of ["mine", "gone", "down"]) node.classList.toggle(flag, Boolean(entry[flag]));
  node.append(make("i", { className: "line" }), faceNode(entry));
  return node;
}

function slide(track) {
  track.style.transition = "none";
  track.style.transform = `translateX(${STEP}px)`;
  void track.offsetWidth; // the shifted place is laid out before the slide back
  track.style.transition = "";
  track.style.transform = "translateX(0)";
}

export function makeInitiative(root) {
  const blank = { fight: null, round: 0, ids: [], moved: false, last: null };
  let memory = blank;
  const track = make("div", { className: "track" });
  const who = make("span", { className: "who" });
  const frame = make("span", { className: "frame" }, [who]);
  root.style.setProperty("--step", `${STEP}px`);
  // the model of each fighter seen standing: one caught off the board is no figure in the snapshot any more
  const models = new Map();
  const withModel = (entry) => {
    if (entry.model) models.set(entry.id, entry.model);
    return entry.model || !models.has(entry.id) ? entry : { ...entry, model: models.get(entry.id) };
  };

  return function render(view) {
    root.hidden = !view;
    if (!view) {
      memory = blank;
      return;
    }
    const fight = view.strip
      .map((entry) => entry.id)
      .sort()
      .join(",");
    memory = rememberTurn(memory, fight, view.round, view.current);
    const reel = reelOf(view.strip.map(withModel), memory.ids);
    clear(track);
    track.append(
      ...reel.past.map((slot) => slotNode(slot, "past")),
      slotNode({ entry: reel.current, fade: 0 }, "now"),
      ...reel.future.map((slot) => slotNode(slot, "next")),
    );
    who.textContent = reel.current.name;
    // the frame at the middle: as many steps at each side
    root.style.setProperty("--reach", String(reel.future.length));
    if (!root.firstChild) root.append(track, frame);
    if (memory.moved) slide(track);
  };
}
