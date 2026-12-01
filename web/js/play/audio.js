// The one voice of the page. A line comes as sentence clips (beat.clips, else its one beat.audio): once the page was
// clicked they play back to back on the Web Audio clock, a sentence pause apart (play/clips.js); where Web Audio
// is not running, the single <audio> element plays them one after the other. A line ends when its last clip ends;
// when the page is muted, the line has no audio, its first clip fails, or the browser has not been clicked yet (no
// autoplay with sound before a click), it ends after its ms instead (divided by ?speed when muted). A voice that
// has not started within 20 s is given up; a later clip that is late or lost shows nothing (the text is on screen);
// one that started but never reports its end (a stalled download) ends a few seconds after its length. Mute,
// volume and speech speed: play/tuning.js. A faster voice plays on the <audio> element with its pitch kept (Web
// Audio would make it squeak); a line without voice then lasts its ms divided by the speech speed and by ?speed.
// Every timer runs on the play clock (play/clock.js): while the table is paused (docs/SPEC.md 5b) the voice stops
// mid-word (the element paused, the Web Audio context suspended) and goes on from there at the release; a line
// asked for while paused starts at the release.
//
//   makeVoice(audioEl, {muted, speed}, {makeContext, clock}?) -> {playLine(beat) -> Promise, skip(), stop(),
//                     muted(), setMuted(on), onMuted(fn(on)) -> off(), volume(), setVolume(0..1), speed(),
//                     setSpeed(n), unlocked(), unlock()}
//     makeContext() -> an AudioContext (default: the browser's; tests pass a fake, or none)
//     clock: the play clock (default: the page's)

import { playClips } from "./clips.js";
import { playClock } from "./clock.js";
import { lineMs, VOICE_START_MS } from "./timing.js";
import { makeTuning } from "./tuning.js";

const STALL_SLACK_MS = 4000;
const LATE_CLIP_MS = 20000; // a later clip is waited for this long (the server's own wait), then left out
const SILENCE = "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=";

function silent(clock, speed, beat, done) {
  const timer = clock.setTimeout(done, lineMs(beat, speed));
  return { stop: () => clock.clearTimeout(timer) };
}

// How long a voice that is playing may go on: its length (or its ms) at its rate, and a little more.
function playingLimit(audio, beat, rate) {
  const length = Number.isFinite(audio.duration) ? audio.duration * 1000 : lineMs(beat, 1);
  return length / rate + STALL_SLACK_MS;
}

// The <audio> element at the speech speed and volume; a new src goes back to defaultPlaybackRate, so both are set.
function tune(audio, tuning) {
  audio.preservesPitch = true;
  audio.defaultPlaybackRate = tuning.speed;
  audio.playbackRate = tuning.speed;
  audio.volume = tuning.volume;
}

export function clipsOf(beat) {
  if (Array.isArray(beat.clips) && beat.clips.length) return beat.clips;
  return beat.audio ? [beat.audio] : [];
}

// Play the line's clips on the <audio> element, one after the other. It ends with the last, after the rest of its
// ms when the audio fails, at once when it has not started within VOICE_START_MS, or when a clip plays far past
// its length. A play() refused because the pause stopped it is not a failure: the release plays on.
function voiced(clock, audio, beat, done, tuning) {
  const startedAt = clock.now();
  const clips = clipsOf(beat);
  let at = 0;
  let fallback = null;
  let stall = null;
  let startLimit = null;
  const giveUp = () => {
    clock.clearTimeout(startLimit);
    clock.clearTimeout(fallback);
    clock.clearTimeout(stall);
    const rest = Math.max(0, lineMs(beat, tuning.speed) - (clock.now() - startedAt));
    fallback = clock.setTimeout(done, rest);
  };
  const playOn = () =>
    audio.play().catch(() => {
      if (!clock.held()) giveUp();
    });
  startLimit = clock.setTimeout(done, VOICE_START_MS);
  const play = () => {
    audio.src = clips[at];
    audio.muted = tuning.muted; // muted in the middle of the line: its next clips stay silent
    tune(audio, tuning);
    playOn();
  };
  audio.onplaying = () => {
    clock.clearTimeout(startLimit);
    clock.clearTimeout(stall);
    stall = clock.setTimeout(done, playingLimit(audio, beat, tuning.speed));
  };
  audio.onended = () => {
    at += 1;
    if (at < clips.length) return play();
    return done();
  };
  audio.onerror = () => (at > 0 ? audio.onended() : giveUp()); // a later clip lost: the line goes on
  play();
  return {
    stop() {
      clock.clearTimeout(startLimit);
      clock.clearTimeout(fallback);
      clock.clearTimeout(stall);
      audio.onplaying = audio.onended = audio.onerror = null;
      audio.pause();
    },
    hold: () => audio.pause(),
    release: playOn,
  };
}

function fetchClip(ctx) {
  return (url) =>
    fetch(url)
      .then((answer) => (answer.ok ? answer.arrayBuffer() : Promise.reject(new Error(`${answer.status}`))))
      .then((bytes) => ctx.decodeAudioData(bytes));
}

// Play the line's clips back to back on the Web Audio clock (play/clips.js); a pause suspends that clock.
function scheduled(clock, sound, beat, done) {
  const startedAt = clock.now();
  let fallback = null;
  const limit = (i) => (i === 0 ? VOICE_START_MS : LATE_CLIP_MS);
  const run = playClips(sound.ctx, fetchClip(sound.ctx), clipsOf(beat), { output: sound.gain, limit, clock });
  run.done.then((how) => {
    if (how === "played") return done();
    if (how !== "failed") return undefined;
    const rest = Math.max(0, lineMs(beat, 1) - (clock.now() - startedAt));
    fallback = clock.setTimeout(done, rest);
    return undefined;
  });
  return {
    stop() {
      clock.clearTimeout(fallback);
      run.stop();
    },
  };
}

// The Web Audio clock stands still with the table: every clip scheduled on it waits where it was.
function holdSound(sound, held) {
  if (!sound) return;
  const change = held ? sound.ctx.suspend : sound.ctx.resume;
  change?.call(sound.ctx)?.catch?.(() => {});
}

function browserContext() {
  const Context = globalThis.AudioContext || globalThis.webkitAudioContext;
  return Context ? new Context() : null;
}

// The Web Audio context, made on the first click (a context made before one stays suspended), with one gain for
// the mute button and the volume.
function makeSound(makeContext, level) {
  try {
    const ctx = makeContext();
    if (!ctx) return null;
    const gain = ctx.createGain();
    gain.gain.value = level;
    gain.connect(ctx.destination);
    ctx.resume?.().catch?.(() => {});
    return { ctx, gain };
  } catch {
    return null;
  }
}

// A line asked for while the clock is held starts at the release (unless it was stopped first).
function later(clock, begin) {
  let run = null;
  const off = clock.onHold((held) => {
    if (held || run) return;
    off();
    run = begin();
  });
  return {
    stop() {
      off();
      run?.stop();
    },
    hold: () => run?.hold?.(),
    release: () => run?.release?.(),
  };
}

export function makeVoice(audio, flags, { makeContext = browserContext, clock = playClock } = {}) {
  const { tuning, level, controls } = makeTuning(audio, flags);
  let unlocked = false;
  let current = null; // {end, run}

  // How a line is played: as text (muted, no clips, not clicked yet), on the Web Audio clock (running, at 1x),
  // else on the <audio> element.
  function start(beat, end) {
    const useVoice = clipsOf(beat).length && !tuning.muted && unlocked;
    if (!useVoice) return silent(clock, flags.speed * tuning.speed, beat, end);
    const running = tuning.sound && tuning.sound.ctx.state === "running" && tuning.speed === 1;
    return running ? scheduled(clock, tuning.sound, beat, end) : voiced(clock, audio, beat, end, tuning);
  }

  clock.onHold((held) => {
    holdSound(tuning.sound, held);
    const run = current && current.run;
    if (!run) return;
    if (held) run.hold?.();
    else run.release?.();
  });

  function playLine(beat) {
    if (current) current.end();
    return new Promise((resolve) => {
      const line = {
        run: null,
        end() {
          if (current !== line) return;
          current = null;
          line.run?.stop();
          resolve();
        },
      };
      current = line;
      line.run = clock.held() ? later(clock, () => start(beat, line.end)) : start(beat, line.end);
    });
  }

  function unlock() {
    if (unlocked) return;
    unlocked = true;
    audio.src = SILENCE;
    audio.play().catch(() => {});
    tuning.sound = makeSound(makeContext, level());
  }

  return {
    ...controls,
    playLine,
    skip: () => current && current.end(),
    stop: () => current && current.end(),
    unlocked: () => unlocked,
    unlock,
  };
}
