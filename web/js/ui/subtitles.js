// The subtitle, bottom centre: the speaker's name (in the colour the story log uses) over what they say. The
// narrator's name is not shown; its text is in italics. A player's own words are in blue sans. The words come a
// sentence at a time, each when the voice reaches it (its share of the line's time: play/timing.js lineMs at the
// voice's speed), into a box of a fixed height: the newest at the bottom, the old rising and fading out at the top
// (owner, 2026-11-22: "scroll and fade away ... not such large walls of text"; css/deck.css). The subtitle fades a
// moment after its line ends unless the next line replaces it.
//
//   makeSubtitles(root, {clock?, speed()?}) -> {show(beat, kind), done(beat), clear(), dispose()}
//   chunksOf(words) -> [sentence]   a long sentence is cut at a comma or a semicolon near its middle

import { speakerColour } from "./colours.js";
import { shownText } from "./spoken.js";
import { playClock } from "../play/clock.js";
import { lineMs } from "../play/timing.js";
import { make } from "./dom.js";

const LINGER_MS = 700;
const LONG = 130; // characters: a sentence longer than this is cut in two
const SENTENCE = /(?<=[.!?…])\s+(?=\S)/;

function halves(sentence) {
  if (sentence.length <= LONG) return [sentence];
  const middle = sentence.length / 2;
  const cuts = [...sentence.matchAll(/[,;:—] /g)].map((m) => m.index + 1);
  if (!cuts.length) return [sentence];
  const at = cuts.reduce((best, cut) => (Math.abs(cut - middle) < Math.abs(best - middle) ? cut : best));
  return [...halves(sentence.slice(0, at).trim()), ...halves(sentence.slice(at).trim())];
}

export function chunksOf(words) {
  return words
    .split(SENTENCE)
    .map((s) => s.trim())
    .filter(Boolean)
    .flatMap(halves);
}

export function makeSubtitles(root, { clock = playClock, speed = () => 1 } = {}) {
  const who = root.querySelector(".who");
  const text = root.querySelector(".text");
  let shownSeq = null;
  let fade = null;
  let coming = []; // the timers of the sentences still to come

  function stopComing() {
    for (const id of coming) clock.clearTimeout(id);
    coming = [];
  }

  function add(chunk) {
    text.append(make("span", { className: "chunk", text: chunk }));
  }

  function show(beat, kind) {
    clock.clearTimeout(fade);
    fade = null;
    stopComing();
    shownSeq = beat.seq;
    who.textContent = kind === "narrator" ? "" : beat.name || beat.by;
    root.style.setProperty("--who", speakerColour(beat.by, kind));
    root.className = `on ${kind}`;
    text.textContent = "";
    const chunks = chunksOf(shownText(beat.text));
    const total = lineMs(beat, speed());
    const length = chunks.reduce((sum, c) => sum + c.length, 0) || 1;
    let before = 0;
    for (const chunk of chunks) {
      const at = (total * before) / length;
      before += chunk.length;
      if (at <= 0) add(chunk);
      else coming.push(clock.setTimeout(() => add(chunk), at));
    }
  }

  function done(beat) {
    if (beat.seq !== shownSeq) return;
    clock.clearTimeout(fade);
    fade = clock.setTimeout(() => {
      fade = null;
      if (shownSeq === beat.seq) root.classList.remove("on");
    }, LINGER_MS);
  }

  function clearAll() {
    clock.clearTimeout(fade);
    fade = null;
    stopComing();
    shownSeq = null;
    root.className = "";
  }

  return { show, done, clear: clearAll, dispose: clearAll };
}
