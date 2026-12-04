// A cutscene, cinematic (owner, 2026-11-22: "cutscenes should be cinematic, with visuals that match the narration,
// a little animated"): its painting fills the screen for the whole scene, drifting slowly (css/cutscene.css), with
// a warm flicker of light over it; the scene's title shows for TITLE_MS, then fades. A second `on` beat of the same
// scene (the opening: the pass, then the village) cross-fades to its new still. While someone speaks, their painted
// face slides in from a side (the next speaker from the other), with their name; the narrator shows none. Only the
// subtitles and Skip stay over it (body.cine-full). The off beat fades it all out, but only once the board stands
// behind it (`until`: play/curtain.js): the painting never gives way to an empty or half-loaded board. A scene that
// opens meanwhile keeps the painting. Letterbox bars frame it.
//
//   makeCutscene({card, bars, faceOf(id)?}) -> {open(beat) -> Promise, close({until()?}) -> Promise, reset(),
//     sync(state), speak(beat), quiet(), active()}
//     close: until() -> a promise of the board standing; the painting and the put-away controls stay till then
//     active(): a scene's painting is up and the scene goes on (false from the off beat, also while it waits)
//     faceOf(id) -> the url of that figure's face, or null: a hero's portrait, else art/faces/<model>.jpg (main.js)
//     sync(state): a screen that reconnects in the middle of a cutscene gets the bars (no painting), with the title
//     if this page saw the cutscene begin.

import { TITLE_MS } from "../play/timing.js";
import { playClock } from "../play/clock.js";
import { make } from "./dom.js";

const wait = (ms) => playClock.wait(ms); // play time: it stands still while the table is paused
const FADE_MS = 700;

function parts(card) {
  const backs = [...card.querySelectorAll(".tc-back")]; // a real NodeList has no push
  while (backs.length < 2) {
    const back = make("div", { className: "tc-back" });
    card.prepend ? card.prepend(back) : card.append(back);
    backs.push(back);
  }
  const light = card.querySelector(".tc-light") || make("div", { className: "tc-light" });
  const face = make("img", { attrs: { alt: "", draggable: "false" } });
  const name = make("div", { className: "tc-name" });
  const speaker = card.querySelector(".tc-speaker") || make("div", { className: "tc-speaker" }, [face, name]);
  if (!light.parent) card.append(light);
  if (!speaker.parent) card.append(speaker);
  return { backs, light, speaker, title: card.querySelector(".tc-title") };
}

// The speaker's face at a side: the next speaker comes from the other side; the narrator shows none.
function makeSpeaker(speaker, faceOf) {
  let last = null;
  let right = false;
  function quiet() {
    speaker.classList.remove("on");
  }
  function speak(beat) {
    const face = beat.by && beat.by !== "narrator" ? faceOf(beat.by) : null;
    if (!face) return quiet();
    if (beat.by !== last) right = last === null ? false : !right;
    last = beat.by;
    speaker.querySelector("img").setAttribute("src", face);
    speaker.querySelector(".tc-name").textContent = beat.name || "";
    speaker.classList.toggle("right", right);
    speaker.classList.add("on");
  }
  return { speak, quiet };
}

// Two stills on top of each other: a new one fades in over the old, its slow drift starting again.
function makeStills(backs) {
  let front = 0;
  return (backdrop) => {
    front = 1 - front;
    const next = backs[front];
    next.style.backgroundImage = backdrop ? `url("${backdrop}")` : "none";
    next.classList.remove("on");
    void next.offsetWidth; // the drift starts again for the new still
    next.classList.add("on");
    backs[1 - front].classList.remove("on");
  };
}

export function makeCutscene({ card, bars, faceOf = () => null }) {
  const { backs, speaker, title } = parts(card);
  const still = makeStills(backs);
  const { speak, quiet } = makeSpeaker(speaker, faceOf);
  const barTitle = bars.querySelector(".cs-title");
  const titles = new Map(); // cutscene id -> its title, from the on beats this page saw
  let run = 0;
  let showing = null; // the id of the scene on screen

  function letterbox(on, text = "") {
    barTitle.textContent = text;
    document.body.classList.toggle("cine", on);
  }

  async function open(beat) {
    still(beat.backdrop);
    if (showing === beat.id && !card.hidden) return; // the scene's next still: no title again
    const mine = ++run;
    showing = beat.id;
    titles.set(beat.id, beat.title || "");
    title.textContent = beat.title || "";
    title.classList.remove("gone");
    card.classList.remove("out");
    card.hidden = false;
    document.body.classList.add("cine-full");
    letterbox(true, beat.title || "");
    await wait(TITLE_MS);
    if (mine === run) title.classList.add("gone");
  }

  async function close({ until = null } = {}) {
    const mine = ++run;
    showing = null;
    quiet();
    if (until) await until(); // the board loads behind the painting; a scene that opens meanwhile keeps it
    if (mine !== run) return;
    letterbox(false);
    document.body.classList.remove("cine-full");
    card.classList.add("out");
    await wait(FADE_MS);
    if (mine !== run) return;
    card.hidden = true;
    card.classList.remove("out");
  }

  function reset() {
    run += 1;
    showing = null;
    quiet();
    card.classList.remove("out");
    card.hidden = true;
    document.body.classList.remove("cine-full");
  }

  function sync(state) {
    if (!state || !state.cutscene) letterbox(false);
    else letterbox(true, titles.get(state.cutscene) || "");
  }

  return { open, close, reset, sync, speak, quiet, active: () => showing !== null };
}
