// Settings > Sound, for this browser (docs/SPEC.md 5b): the voices' volume, the title music's volume, the volume of
// the interface sounds (play/sfx.js, localStorage "sfx-volume"), the speech speed and sound on or off (which
// silences the music and the interface sounds too: the page tells them when the voice is muted).
// The music keeps its volume itself (play/music.js, localStorage "music-volume"), and so does the ambience under
// it (music.ambience, play/page-music.js: "ambience-volume"); its slider shows when the page's music has one.
// Each change goes to the page's voice player at once (play/audio.js keeps it in localStorage: "voice-volume",
// "voice-speed", and "muted", the mute button's own flag); the tab shows the player's values each time it opens.
//
//   makeSoundTab({pane, voice, music?}) -> {show()}

import { make } from "../dom.js";
import { pageSfx } from "../../play/sfx.js";
import { choiceButtons, lead, note, row } from "./parts.js";

const SPEEDS = [1, 1.25, 1.5, 2];

// A volume slider of 0 to 100 %, for the voices, the music or the interface sounds; it shows the player's own value when the tab opens.
function volumeRow({ label, className, step, player }) {
  const input = make("input", {
    className: `set-range ${className}`,
    attrs: { "type": "range", "min": "0", "max": "100", step, "aria-label": label },
  });
  const shown = make("span", { className: "set-value" });
  const paint = () => (shown.textContent = `${input.value}%`);
  input.addEventListener("input", () => {
    player.setVolume(Number(input.value) / 100);
    paint();
  });
  const show = () => {
    input.value = String(Math.round(player.volume() * 100));
    paint();
  };
  return { node: row(label, [input, shown]), show };
}

function speedRow(voice) {
  const items = SPEEDS.map((value) => ({ value, text: `${value}x` }));
  const buttons = choiceButtons(
    items,
    (value) => {
      voice.setSpeed(value);
      buttons.mark(value);
    },
    "speed",
  );
  return { node: row("Speech speed", [buttons.node]), show: () => buttons.mark(voice.speed()) };
}

function onOffRow(voice) {
  const items = [
    { value: true, text: "On" },
    { value: false, text: "Off" },
  ];
  const buttons = choiceButtons(
    items,
    (on) => {
      voice.setMuted(!on);
      if (on) voice.unlock(); // a click: the browser lets the page play sound from now on
      buttons.mark(on);
    },
    "sound-on",
  );
  return { node: row("Sound", [buttons.node]), show: () => buttons.mark(!voice.muted()) };
}

export function makeSoundTab({ pane, voice, music = null }) {
  const rows = [volumeRow({ label: "Voices volume", className: "volume-input", step: "5", player: voice })];
  if (music)
    rows.push(volumeRow({ label: "Music volume", className: "music-input", step: "1", player: music }));
  if (music && music.ambience)
    rows.push(
      volumeRow({ label: "Ambience volume", className: "ambience-input", step: "1", player: music.ambience }),
    );
  rows.push(volumeRow({ label: "Effects volume", className: "sfx-input", step: "5", player: pageSfx }));
  rows.push(speedRow(voice), onOffRow(voice));
  pane.append(
    lead(
      music ? "How the voices and the music sound on this screen." : "How the voices sound on this screen.",
    ),
    ...rows.map((r) => r.node),
    note("These are kept in this browser only. The other players choose their own."),
  );
  return { show: () => rows.forEach((r) => r.show()) };
}
