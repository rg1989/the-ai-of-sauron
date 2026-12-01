// The recipes of the interface sounds, as the old game had them (archive: web/js/core/sfx.js): each is a few
// tones and bursts of filtered noise on the Web Audio clock. No sound file is loaded.
//
//   RECIPES[name](kit)   kit: {t, tone, hiss, ctx, out, verb} (play/sfx.js)
//     tone(type, from, to, at, seconds, peak, attack?, wet?)        an oscillator that glides from one pitch to another
//     hiss(at, seconds, peak, filter, from, to, q?, attack?, wet?)  noise through a filter that sweeps
//     wet: how much of it goes through the small room's echo (0: none)

const CHIME = [523.25, 659.25, 783.99, 1046.5]; // C major, upward
const BRASS = [146.83, 220, 293.66, 369.99]; // D major

// A slow brass swell under the drum of "begin": four saw waves that open up through a low-pass filter.
function swell({ ctx, out, verb }, t, pitch) {
  const wave = ctx.createOscillator();
  const filter = ctx.createBiquadFilter();
  const gain = ctx.createGain();
  const wet = ctx.createGain();
  wave.type = "sawtooth";
  wave.frequency.value = pitch;
  filter.type = "lowpass";
  filter.frequency.setValueAtTime(260, t + 0.3);
  filter.frequency.exponentialRampToValueAtTime(2600, t + 1.5);
  gain.gain.setValueAtTime(0.0001, t + 0.3);
  gain.gain.exponentialRampToValueAtTime(0.05, t + 1.4);
  gain.gain.exponentialRampToValueAtTime(0.0001, t + 2.9);
  wave.connect(filter).connect(gain).connect(out);
  wet.gain.value = 0.5;
  gain.connect(wet).connect(verb);
  wave.start(t + 0.3);
  wave.stop(t + 3);
}

export const RECIPES = {
  // the pointer comes over a menu entry: a faint tick
  hover({ t, tone, hiss }) {
    hiss(t, 0.018, 0.05, "bandpass", 3800, 3800, 6);
    tone("sine", 2400, 2200, t, 0.03, 0.012);
  },
  // a button: a soft wooden tap
  click({ t, tone, hiss }) {
    tone("triangle", 540, 360, t, 0.07, 0.22);
    hiss(t, 0.012, 0.12, "bandpass", 2200, 2200, 3);
    tone("sine", 1620, 1600, t, 0.12, 0.02);
  },
  // a choice made (a hero taken, a square or a figure on the board): two small bells
  pick({ t, tone, hiss }) {
    tone("sine", 1760, 1760, t, 0.28, 0.07, 0.003, 0.4);
    tone("sine", 2637, 2637, t + 0.035, 0.32, 0.05, 0.003, 0.5);
    hiss(t, 0.01, 0.06, "highpass", 6000, 6000);
  },
  // a menu or a panel opens: a rising breath
  open({ t, tone, hiss }) {
    hiss(t, 0.26, 0.1, "bandpass", 380, 2600, 1.4, 0.08, 0.3);
    tone("sine", 220, 330, t + 0.02, 0.2, 0.03);
  },
  // it closes: a falling breath and a low thump
  close({ t, tone, hiss }) {
    hiss(t, 0.2, 0.08, "bandpass", 2000, 300, 1.4, 0.03);
    tone("sine", 120, 62, t + 0.08, 0.14, 0.12);
  },
  // a tab or a page turns: a paper rustle
  page({ t, hiss }) {
    for (let i = 0; i < 4; i++) {
      hiss(t + i * 0.035, 0.05, 0.05 - i * 0.008, "highpass", 1400 + i * 500, 2400, 0.8, 0.004);
    }
  },
  // a story chosen, a question answered yes: a rising chime
  confirm({ t, tone }) {
    CHIME.forEach((pitch, i) => {
      tone("sine", pitch, pitch, t + i * 0.045, 1.1, 0.06, 0.004, 0.6);
      tone("sine", pitch * 2.01, pitch * 2.01, t + i * 0.045, 0.5, 0.012, 0.004, 0.6);
    });
  },
  // the adventure begins: a drum, a blade drawn, a brass swell
  begin(kit) {
    const { t, tone, hiss } = kit;
    tone("sine", 95, 38, t, 0.55, 0.7, 0.003);
    hiss(t, 0.25, 0.25, "lowpass", 400, 120, 0.7, 0.002, 0.4);
    hiss(t + 0.28, 0.42, 0.06, "bandpass", 3000, 9000, 4, 0.01, 0.5);
    for (const pitch of BRASS) swell(kit, t, pitch);
  },
};
