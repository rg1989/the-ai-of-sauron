// The zone music's player: it plays the folder the choice gives (play/music-choice.js trackFor) and chooses nothing
// itself. As the old game's music player (archive: web/js/play/music.js): a new folder fades in from silence while
// the old one fades out; one track loops, a folder of several plays them one after another and round again; the
// music ducks to DUCK of its volume while a voice speaks (play/music-levels.js holds every level). A hush (a cutscene's title card, the menu screens) fades
// it out and pauses it; its end fades it back. Sound off pauses it at once; a page opened with ?mute=1 never plays
// (it still knows what it would play: state()). The volume is the title music's, from Settings > Sound.
// A browser plays no sound before a click: a refused play() waits for unlock(). Every fade is kept in state().fades
// (the last few) for the probe.
//
//   DUCK
//   makeMusicPlayer({makeAudio, every(fn, ms) -> stop, never, soundOn, volume, duck: the level under a voice})
//     -> {play(choice | null, why), hush(on, why), duck(on), setSoundOn(on), setVolume(0..1), unlock(), state()}

import { DUCK, MUSIC_LEVEL } from "./music-levels.js";

export { DUCK };
const STEP_MS = 100;
const FADE_MS = 3000; // one folder to the next, a hush and its end
const DUCK_MS = 400;
const KEPT_FADES = 12;

function repeat(fn, ms) {
  const timer = setInterval(fn, ms);
  return () => clearInterval(timer);
}

const clamp = (value) => Math.min(1, Math.max(0, value));

// One fade at a time for one element: a new one ends the one before. `then` runs at its end.
function makeFade(audio, every) {
  let stop = null;
  const end = () => {
    if (stop) stop();
    stop = null;
  };
  function to(target, ms, then = () => {}) {
    end();
    const from = audio.volume;
    const steps = Math.max(1, Math.round(ms / STEP_MS));
    let step = 0;
    stop = every(() => {
      step += 1;
      audio.volume = clamp(from + ((target - from) * step) / steps);
      if (step < steps) return;
      end();
      then();
    }, STEP_MS);
  }
  return { to, end };
}

// One folder on one element: its tracks in turn.
function makeDeck(makeAudio, every, choice, onDispose) {
  const audio = makeAudio();
  let index = 0;
  audio.loop = choice.tracks.length === 1;
  audio.preload = "auto";
  audio.volume = 0;
  audio.src = choice.tracks[0];
  const onEnded = () => {
    if (audio.loop) return;
    index = (index + 1) % choice.tracks.length;
    audio.src = choice.tracks[index];
    audio.play();
  };
  audio.addEventListener("ended", onEnded);
  const fade = makeFade(audio, every);
  function dispose() {
    fade.end();
    audio.removeEventListener?.("ended", onEnded);
    audio.pause();
    audio.src = "";
    onDispose?.(audio);
  }
  return { audio, folder: choice.folder, fade, track: () => choice.tracks[index], dispose };
}

// What the player knows now (one object, so the controls below can change it).
function makeLive({ never, soundOn, volume, duck }) {
  const live = {
    deck: null,
    fading: new Set(),
    level: volume,
    on: soundOn,
    hushed: false,
    ducked: false,
    never,
    fades: [],
  };
  live.target = () => (live.never || !live.on || live.hushed ? 0 : live.level * (live.ducked ? duck : 1));
  live.folder = () => (live.deck ? live.deck.folder : null);
  live.tell = (from, to, why) => live.fades.push({ from, to, why }) > KEPT_FADES && live.fades.shift();
  return live;
}

function stateOf(live) {
  const deck = live.deck;
  return {
    folder: live.folder(),
    track: deck ? deck.track() : null,
    paused: deck ? deck.audio.paused : true,
    volume: deck ? deck.audio.volume : 0,
    target: live.target(),
    hushed: live.hushed,
    ducked: live.ducked,
    soundOn: live.on,
    never: live.never,
    fades: live.fades.slice(),
  };
}

export function makeMusicPlayer(options) {
  const {
    makeAudio,
    onDispose = null,
    every = repeat,
    never = false,
    soundOn = true,
    volume = MUSIC_LEVEL,
    duck = DUCK,
  } = options;
  const live = makeLive({ never, soundOn, volume, duck });

  function start(current) {
    Promise.resolve(current.audio.play()).then(
      () => live.deck === current && settle(FADE_MS), // a hush meanwhile fades it out and pauses it
      () => {}, // no click yet: unlock() tries again
    );
  }

  // The current folder toward the level it should have now: started, faded, or faded out and paused.
  function settle(ms) {
    const current = live.deck;
    if (!current) return;
    if (live.target() === 0) {
      if (!current.audio.paused) current.fade.to(0, ms, () => current.audio.pause());
      return;
    }
    if (current.audio.paused) start(current);
    else current.fade.to(live.target(), ms);
  }

  function retire(old) {
    live.fading.add(old);
    old.fade.to(0, FADE_MS, () => {
      live.fading.delete(old);
      old.dispose();
    });
  }

  function play(choice, why = "") {
    const folder = choice ? choice.folder : null;
    if (folder === live.folder()) return;
    live.tell(live.folder(), folder, why);
    const old = live.deck;
    if (old) retire(old);
    live.deck = choice ? makeDeck(makeAudio, every, choice, onDispose) : null;
    settle(FADE_MS);
  }

  return { play, ...controls(live, settle, start), state: () => stateOf(live) };
}

function controls(live, settle, start) {
  return {
    hush(next, why = "") {
      if (Boolean(next) === live.hushed) return;
      live.hushed = Boolean(next);
      const folder = live.folder();
      live.tell(live.hushed ? folder : null, live.hushed ? null : folder, why); // to silence, and back
      settle(FADE_MS);
    },
    duck(next) {
      live.ducked = Boolean(next);
      settle(DUCK_MS);
    },
    setSoundOn(next) {
      live.on = Boolean(next);
      if (live.on) return settle(FADE_MS);
      for (const old of [...live.fading]) {
        live.fading.delete(old);
        old.dispose();
      }
      if (!live.deck) return undefined;
      live.deck.fade.end();
      live.deck.audio.pause();
      return undefined;
    },
    setVolume(value) {
      live.level = value;
      settle(STEP_MS);
    },
    unlock: () => live.deck && live.deck.audio.paused && live.target() > 0 && start(live.deck),
  };
}
