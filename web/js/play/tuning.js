// The voice's sound choices on this page (play/audio.js): mute, the voices' volume and the speech speed, each kept
// in localStorage as it changes and read back by every new page ("muted", "voice-volume" 0 to 1, "voice-speed" 0.5
// to 3). A line already speaking goes on at the new volume and speed; muted, it goes on silently.
//
//   makeTuning(audio, flags) -> {tuning, level(), controls}
//     tuning: {muted, volume, speed, sound}   sound: the Web Audio {ctx, gain} once the page was clicked
//     level(): the gain now (0 when muted)
//     controls: {muted(), setMuted(on), onMuted(fn(on)) -> off, volume(), setVolume(v), speed(), setSpeed(n)}

const VOLUME = { name: "voice-volume", fallback: 1, ok: (n) => n >= 0 && n <= 1 };
const SPEED = { name: "voice-speed", fallback: 1, ok: (n) => n >= 0.5 && n <= 3 };

function store(name, value) {
  try {
    localStorage.setItem(name, String(value));
  } catch {
    // a page without storage keeps the choice for this visit only
  }
}

function storedNumber(kind) {
  try {
    const text = localStorage.getItem(kind.name);
    const value = text === null ? NaN : Number(text);
    return Number.isFinite(value) && kind.ok(value) ? value : kind.fallback;
  } catch {
    return kind.fallback;
  }
}

function checked(kind, value, now) {
  const number = Number(value);
  return Number.isFinite(number) && kind.ok(number) ? number : now;
}

export function makeTuning(audio, flags) {
  const tuning = {
    muted: flags.muted,
    volume: storedNumber(VOLUME),
    speed: storedNumber(SPEED),
    sound: null,
  };
  const heard = new Set();
  const level = () => (tuning.muted ? 0 : tuning.volume);
  const apply = () => {
    if (tuning.sound) tuning.sound.gain.gain.value = level();
    audio.volume = tuning.volume;
    audio.defaultPlaybackRate = tuning.speed;
    audio.playbackRate = tuning.speed; // a line already speaking goes on at the new speed
  };
  const controls = {
    muted: () => tuning.muted,
    setMuted(on) {
      tuning.muted = on;
      store("muted", on ? "true" : "false");
      audio.muted = on; // a line already speaking goes on silently and still ends with its audio
      apply();
      for (const fn of heard) fn(on);
    },
    onMuted(fn) {
      heard.add(fn);
      return () => heard.delete(fn);
    },
    volume: () => tuning.volume,
    setVolume(value) {
      tuning.volume = checked(VOLUME, value, tuning.volume);
      store(VOLUME.name, tuning.volume);
      apply();
    },
    speed: () => tuning.speed,
    setSpeed(value) {
      tuning.speed = checked(SPEED, value, tuning.speed);
      store(SPEED.name, tuning.speed);
      apply();
    },
  };
  return { tuning, level, controls };
}
