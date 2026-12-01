// How long beats stay up, and the page's sound flags. Pure.
//
//   ROLL_MS          a roll card stays up this long
//   TITLE_MS         a cutscene's title card with its backdrop
//   VOICE_START_MS   a voice that has not started by then is given up (the line ends)
//   lineMs(beat, speed) -> ms a line lasts when it is not voiced (muted, or its audio failed)
//   soundFlags(search, storage) -> {muted, speed}
//     muted: the URL has ?mute=1, or localStorage "muted" is "true" (scripted screens always pass ?mute=1)
//     speed: ?speed=<n> plays muted lines n times faster (default 1)

export const ROLL_MS = 1600;
export const TITLE_MS = 2500;
export const VOICE_START_MS = 20000;

const MIN_READ_MS = 2500;
const MS_PER_CHAR = 55;

export function readingMs(text) {
  return Math.max(MIN_READ_MS, (text || "").length * MS_PER_CHAR);
}

export function lineMs(beat, speed = 1) {
  const ms = typeof beat.ms === "number" && beat.ms > 0 ? beat.ms : readingMs(beat.text);
  return ms / (speed > 0 ? speed : 1);
}

function storedMuted(storage) {
  try {
    return Boolean(storage) && storage.getItem("muted") === "true";
  } catch {
    return false;
  }
}

export function soundFlags(search, storage) {
  const params = new URLSearchParams(search || "");
  const speed = Number(params.get("speed"));
  return {
    muted: params.get("mute") === "1" || storedMuted(storage),
    speed: Number.isFinite(speed) && speed > 0 ? speed : 1,
  };
}
