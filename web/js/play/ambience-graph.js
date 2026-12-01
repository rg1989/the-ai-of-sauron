// The muffle of the zone's outdoor ambience in the page's audio graph: each loop's element -> a low-pass filter ->
// a gain -> the speakers. Indoors the filter closes to INDOORS.hz and the gain drops to INDOORS.gain
// (play/music-levels.js), gliding there; outdoors both open again. Without an audio context (a page opened with
// ?mute=1, a browser without Web Audio) the loops play plain and the state says so. A browser starts a context
// suspended until the first click: resume() is the page's unlock.
//
//   makeMuffle(context | null) -> {connect(audio), set(muffled), resume(), state() -> {muffled, graph, ...}}
//   audioContext(never) -> a new AudioContext, or null (?mute=1, none in this browser)

import { INDOORS, OPEN_HZ } from "./music-levels.js";

const GLIDE_S = 0.6; // the time constant of the change, in seconds of the audio clock

export function audioContext(never) {
  const Context = globalThis.AudioContext || globalThis.webkitAudioContext;
  if (never || !Context) return null;
  try {
    return new Context();
  } catch {
    return null;
  }
}

export function makeMuffle(context) {
  const live = { muffled: false };
  if (!context) {
    return {
      connect() {},
      disconnect() {},
      set: (on) => (live.muffled = Boolean(on)),
      resume() {},
      state: () => ({ muffled: live.muffled, graph: false }),
    };
  }
  const filter = context.createBiquadFilter();
  filter.type = "lowpass";
  filter.frequency.value = OPEN_HZ;
  const gain = context.createGain();
  filter.connect(gain);
  gain.connect(context.destination);
  const sources = new WeakMap();
  return {
    connect(audio) {
      const source = context.createMediaElementSource(audio);
      source.connect(filter);
      sources.set(audio, source);
    },
    disconnect(audio) {
      const source = sources.get(audio);
      if (!source) return;
      sources.delete(audio);
      source.disconnect?.();
    },
    set(on) {
      live.muffled = Boolean(on);
      const now = context.currentTime;
      filter.frequency.setTargetAtTime(live.muffled ? INDOORS.hz : OPEN_HZ, now, GLIDE_S);
      gain.gain.setTargetAtTime(live.muffled ? INDOORS.gain : 1, now, GLIDE_S);
    },
    resume: () => context.state === "suspended" && context.resume().catch(() => {}),
    state: () => ({
      muffled: live.muffled,
      graph: true,
      context: context.state,
      hz: filter.frequency.value,
      gain: gain.gain.value,
    }),
  };
}
