// The small parts of the HUD: the zone's name (top centre: the name in the zone file the board has loaded), the
// "DM is thinking" mark (while the latest floor is busy with the DM), the sound button, the one "Click to start the
// sound" button (an unmuted page never plays a voice before a click; until then lines play as text), and the fault
// line: a board that cannot start says so on screen; and who is watching (players with no hero, ui/watchers.js).
// The top right buttons (docs/action-panel.md section 5.4) are the panel's kind of button: each names its
// game-icons.net glyph in data-icon (ui/icon-names.js UI_ICONS: story, sound, menu), shown through a CSS mask, and
// its words in data-tip, the styled tooltip (web/css/hud-corner.css); the sound button's tip says whether the
// sound is on, and it is struck through while off.
//
//   makeHud({zone, thinking, mute, gate, fault, voice, watchers?, meId?, corner?}) -> {setZone(name), latest(state),
//     fault(text)}   corner: the #corner element whose buttons get their glyphs
//   thinkingWords(ms) -> the mark's words after ms of waiting: a slow answer says so, then for how long (play-2)

import { watchersLine } from "./watchers.js";
import { iconUrl } from "./icons.js";
import { UI_ICONS } from "./icon-names.js";

const STILL_MS = 12000;
const COUNT_MS = 30000;

export function thinkingWords(ms) {
  if (ms < STILL_MS) return "The DM is thinking";
  if (ms < COUNT_MS) return "The DM is still thinking";
  return `The DM is still thinking (${Math.round(ms / 1000)} s)`;
}

// The mark's words follow the wait, once a second while it shows.
function makeThinking(mark) {
  const words = mark.querySelector(".words");
  let since = null;
  setInterval(() => {
    if (since !== null && words) words.textContent = thinkingWords(Date.now() - since);
  }, 1000);
  return (busy) => {
    mark.hidden = !busy;
    if (busy && since === null) since = Date.now();
    if (!busy) since = null;
    if (!busy && words) words.textContent = thinkingWords(0);
  };
}

function wireSound(mute, gate, voice) {
  const paint = () => {
    const words = voice.muted() ? "Sound is off" : "Sound is on";
    mute.classList.toggle("muted", voice.muted());
    mute.dataset.tip = words;
  };
  mute.addEventListener("click", () => {
    voice.setMuted(!voice.muted());
    voice.unlock();
  });
  voice.onMuted(paint); // Settings > Sound mutes the same voice: the button follows it
  paint();
  if (voice.muted()) return;
  gate.hidden = false;
  const start = () => {
    voice.unlock();
    gate.hidden = true;
    removeEventListener("pointerdown", start, true);
    removeEventListener("keydown", start, true);
  };
  addEventListener("pointerdown", start, true);
  addEventListener("keydown", start, true);
}

// Each corner button's glyph: its data-icon's file as the mask of its .cglyph (a name with no glyph is an error the
// node test catches: tests/js/hud-corner.test.mjs).
export function paintCorner(corner) {
  for (const button of corner.querySelectorAll("button")) {
    const name = UI_ICONS[button.dataset.icon];
    const glyph = button.querySelector(".cglyph");
    if (name && glyph) glyph.style.setProperty("--icon", `url("${iconUrl(name)}")`);
  }
}

export function makeHud(options) {
  const {
    zone,
    thinking,
    mute,
    gate,
    fault,
    voice,
    watchers = null,
    meId = () => null,
    corner = null,
  } = options;
  if (corner) paintCorner(corner);
  wireSound(mute, gate, voice);
  const think = makeThinking(thinking);
  return {
    setZone(name) {
      zone.textContent = name;
    },
    fault(text) {
      fault.textContent = text;
      fault.hidden = false;
    },
    latest(state) {
      think(Boolean(state.floor && state.floor.busy === "dm"));
      if (!watchers) return;
      const line = watchersLine(state, meId());
      watchers.textContent = line;
      watchers.hidden = !line;
    },
  };
}
