// The interface sounds of the page (docs/SPEC.md 5b): a tick, a click, a chime as the player uses the menus and
// the board, made in the browser as the old game made them (play/sfx-recipes.js): no sound file. They are this
// screen's own: they play while the table is paused (a menu is open then), never for the other players. Nothing
// sounds before the page was clicked (the browser's rule), while the sound is off, or on a page with ?mute=1.
// The volume is this browser's (localStorage "sfx-volume", 0 to 1).
//
//   SFX_NAMES                         hover, click, pick, open, close, page, confirm, begin
//   makeSfx({makeContext?, store?, now?}) -> {play(name), unlock(), setSoundOn(on), volume(), setVolume(0..1)}
//     makeContext() -> an AudioContext, or null (default: the browser's; none in a test or an old browser)
//     play(name): an unknown name is an error; the same sound again within REPEAT_MS is left out
//   pageSfx                           the page's own (as play/clock.js has the page's clock)

import { RECIPES } from "./sfx-recipes.js";

export const SFX_NAMES = Object.keys(RECIPES);
const VOLUME_KEY = "sfx-volume";
const VOLUME = 0.5;
const REPEAT_MS = 40; // a held key or a fast pointer never rattles
const ROOM_SECONDS = 1.6;
const ROOM_WET = 0.35;

function browserContext() {
  const Context = globalThis.AudioContext || globalThis.webkitAudioContext;
  return Context ? new Context() : null;
}

function browserStore() {
  try {
    return globalThis.localStorage || null;
  } catch {
    return null;
  }
}

function storedVolume(store) {
  try {
    const text = store ? store.getItem(VOLUME_KEY) : null;
    const value = text === null ? NaN : Number(text);
    return value >= 0 && value <= 1 ? value : VOLUME;
  } catch {
    return VOLUME;
  }
}

// A small room: decaying noise as the echo's impulse.
function roomOf(ctx, out) {
  const length = Math.ceil(ctx.sampleRate * ROOM_SECONDS);
  const impulse = ctx.createBuffer(2, length, ctx.sampleRate);
  for (let channel = 0; channel < 2; channel++) {
    const data = impulse.getChannelData(channel);
    for (let i = 0; i < length; i++) data[i] = (Math.random() * 2 - 1) * (1 - i / length) ** 3;
  }
  const room = ctx.createConvolver();
  const wet = ctx.createGain();
  room.buffer = impulse;
  wet.gain.value = ROOM_WET;
  room.connect(wet).connect(out);
  return room;
}

function noise(ctx, seconds) {
  const buffer = ctx.createBuffer(1, Math.ceil(ctx.sampleRate * seconds), ctx.sampleRate);
  const data = buffer.getChannelData(0);
  for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
  const source = ctx.createBufferSource();
  source.buffer = buffer;
  return source;
}

// The tools a recipe plays with, on one context: tone and hiss (play/sfx-recipes.js).
function kitOf(ctx, out, verb) {
  function shaped(source, at, seconds, peak, attack, wet) {
    const gain = ctx.createGain();
    gain.gain.setValueAtTime(0.0001, at);
    gain.gain.exponentialRampToValueAtTime(peak, at + attack);
    gain.gain.exponentialRampToValueAtTime(0.0001, at + attack + seconds);
    source.connect(gain).connect(out);
    if (wet) {
      const send = ctx.createGain();
      send.gain.value = wet;
      gain.connect(send).connect(verb);
    }
  }

  function tone(type, from, to, at, seconds, peak, attack = 0.004, wet = 0) {
    const wave = ctx.createOscillator();
    wave.type = type;
    wave.frequency.setValueAtTime(from, at);
    if (to !== from) wave.frequency.exponentialRampToValueAtTime(to, at + seconds);
    shaped(wave, at, seconds, peak, attack, wet);
    wave.start(at);
    wave.stop(at + attack + seconds + 0.05);
  }

  function hiss(at, seconds, peak, type, from, to, q = 1, attack = 0.005, wet = 0) {
    const source = noise(ctx, seconds + attack + 0.05);
    const filter = ctx.createBiquadFilter();
    filter.type = type;
    filter.Q.value = q;
    filter.frequency.setValueAtTime(from, at);
    if (to !== from) filter.frequency.exponentialRampToValueAtTime(to, at + seconds);
    shaped(source.connect(filter), at, seconds, peak, attack, wet);
    source.start(at);
    source.stop(at + attack + seconds + 0.05);
  }

  return { ctx, out, verb, tone, hiss };
}

export function makeSfx({
  makeContext = browserContext,
  store = browserStore(),
  now = () => performance.now(),
} = {}) {
  let kit = null;
  let on = true;
  let volume = storedVolume(store);
  const last = {};
  const level = () => (on ? volume : 0);

  function unlock() {
    if (kit) {
      if (kit.ctx.state === "suspended") kit.ctx.resume();
      return;
    }
    const ctx = makeContext();
    if (!ctx) return;
    const out = ctx.createGain();
    out.gain.value = level();
    out.connect(ctx.createDynamicsCompressor()).connect(ctx.destination);
    kit = kitOf(ctx, out, roomOf(ctx, out));
  }

  function play(name) {
    if (!RECIPES[name]) throw new Error(`no sound "${name}": the sounds are ${SFX_NAMES.join(", ")}`);
    if (!kit || !level() || kit.ctx.state !== "running") return;
    if (now() - (last[name] ?? -Infinity) < REPEAT_MS) return;
    last[name] = now();
    RECIPES[name]({ ...kit, t: kit.ctx.currentTime });
  }

  function apply() {
    if (kit) kit.out.gain.value = level();
  }

  return {
    play,
    unlock,
    setSoundOn(next) {
      on = Boolean(next);
      apply();
    },
    volume: () => volume,
    setVolume(next) {
      const value = Number(next);
      if (!(value >= 0 && value <= 1)) return;
      volume = value;
      try {
        if (store) store.setItem(VOLUME_KEY, String(value));
      } catch {
        // a page without storage keeps the choice for this visit only
      }
      apply();
    },
  };
}

export const pageSfx = makeSfx();
