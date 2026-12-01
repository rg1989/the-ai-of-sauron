// The title music (docs/SPEC.md 5b), as the old game had it: its theme plays on the menu screens (the title, the
// story selector, the name question, the party screen and the guest's waiting screen), looped. A browser plays no
// sound before the page was clicked, so a refused play() waits for the first click or key (unlock). It fades out
// when the game begins and comes back on the title. Its volume is this browser's (localStorage "music-volume",
// 0.18 at first, as the old game). Sound off silences it at once; a page opened with ?mute=1 never plays it (the
// test screens: check it by the element's state). A theme that does not load is a fault the page shows.
//
//   TITLE_MUSIC
//   neverFrom(search) -> bool                               ?mute=1: the page never plays the music
//   makeMusic(audio, {never, soundOn, onFault(text), every(fn, ms) -> stop}?)
//     -> {want(on), unlock(), setSoundOn(on), volume(), setVolume(0..1), state()}

import { MUSIC_LEVEL } from "./music-levels.js";

export const TITLE_MUSIC = "/music/title/title-theme.mp3";

const VOLUME_KEY = "music-volume";
const DEFAULT_VOLUME = MUSIC_LEVEL; // play/music-levels.js: every level of the page's music in one place
const STEP_MS = 100;
const FADE_IN_MS = 1500;
const FADE_OUT_MS = 3000;

export function neverFrom(search) {
  return new URLSearchParams(search || "").get("mute") === "1";
}

function storedVolume() {
  try {
    const text = localStorage.getItem(VOLUME_KEY);
    const value = text === null ? NaN : Number(text);
    return Number.isFinite(value) && value >= 0 && value <= 1 ? value : DEFAULT_VOLUME;
  } catch {
    return DEFAULT_VOLUME;
  }
}

function keepVolume(value) {
  try {
    localStorage.setItem(VOLUME_KEY, String(value));
  } catch {
    // a page without storage keeps the volume for this visit only
  }
}

function repeat(fn, ms) {
  const timer = setInterval(fn, ms);
  return () => clearInterval(timer);
}

const clamp = (value) => Math.min(1, Math.max(0, value));

// One fade at a time: a new one (or stop()) ends the one before.
function makeFader(audio, every) {
  let stopFade = null;
  function stop() {
    if (stopFade) stopFade();
    stopFade = null;
  }
  function to(target, ms, then = () => {}) {
    stop();
    const from = audio.volume;
    const steps = Math.max(1, Math.round(ms / STEP_MS));
    let step = 0;
    stopFade = every(() => {
      step += 1;
      audio.volume = clamp(from + ((target - from) * step) / steps);
      if (step < steps) return;
      stop();
      then();
    }, STEP_MS);
  }
  return { to, stop, busy: () => stopFade !== null };
}

function prepare(audio, onFault) {
  audio.addEventListener("error", () => onFault(`The title music did not load (${TITLE_MUSIC}).`));
  audio.loop = true;
  audio.preload = "auto";
  audio.volume = 0;
  audio.src = TITLE_MUSIC;
}

export function makeMusic(audio, { never = false, soundOn = true, onFault = () => {}, every = repeat } = {}) {
  let wanted = false;
  let on = soundOn;
  let level = storedVolume();
  const fader = makeFader(audio, every);
  prepare(audio, onFault);
  const should = () => wanted && on && !never;

  function start() {
    audio.volume = 0;
    const played = audio.play();
    Promise.resolve(played).then(
      () => should() && fader.to(level, FADE_IN_MS),
      () => {}, // no click yet: unlock() tries again
    );
  }

  function update() {
    if (!should()) {
      if (!audio.paused) fader.to(0, FADE_OUT_MS, () => audio.pause());
      return;
    }
    if (audio.paused) start();
    else fader.to(level, FADE_IN_MS);
  }

  return {
    want(next) {
      wanted = Boolean(next);
      update();
    },
    unlock: () => should() && audio.paused && start(),
    setSoundOn(next) {
      on = Boolean(next);
      if (on) return update();
      fader.stop();
      audio.pause();
      return undefined;
    },
    volume: () => level,
    setVolume(value) {
      const number = Number(value);
      if (!Number.isFinite(number) || number < 0 || number > 1) return;
      level = number;
      keepVolume(level);
      if (audio.paused || !should()) return; // a fade out goes on to its end
      fader.stop();
      audio.volume = level;
    },
    state: () => ({ wanted, soundOn: on, never, paused: audio.paused, volume: audio.volume, src: audio.src }),
  };
}
