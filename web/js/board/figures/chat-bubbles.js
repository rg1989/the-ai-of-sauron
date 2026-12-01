// What two figures say in a chat (docs/decisions.md section 2a), pure: no DOM. The server sends the written
// exchange (`lines`, from the act's `chats`); each line goes in turn over its speaker, the first by the one who
// started it, for a time that fits its length, and comes in word by word. Never voiced. The same beat makes the
// same chat on every screen (no randomness here).
//
//   lineMs(text) -> ms                      how long one line shows
//   chatScript(lines) -> [{side, text, at, ms}]   side 0: who, 1: with; at: ms from the start
//   chatMs(lines) -> ms                     how long the whole exchange lasts
//   wordsShown(text, part) -> n             words of a line shown at part 0..1 of its time
//
// game/table/life_chats.py chat_seconds mirrors lineMs and GAP_MS (the partner is busy that long).

export const GAP_MS = 300; // between two lines
const BASE_MS = 1000;
const PER_CHAR_MS = 60; // about 16 characters a second, read at ease
const MIN_MS = 1800;
const MAX_MS = 4800;
const TYPED = 0.35; // share of a line's time over which its words come in

export function lineMs(text) {
  const ms = BASE_MS + PER_CHAR_MS * String(text).length;
  return Math.max(MIN_MS, Math.min(MAX_MS, ms));
}

export function chatScript(lines) {
  let at = 0;
  return lines.map((text, i) => {
    const ms = lineMs(text);
    const line = { side: i % 2, text: String(text), at, ms };
    at += ms + GAP_MS;
    return line;
  });
}

export function chatMs(lines) {
  const script = chatScript(lines);
  const last = script[script.length - 1];
  return last ? last.at + last.ms : 0;
}

export function wordsOf(text) {
  return String(text).split(/\s+/).filter(Boolean);
}

export function wordsShown(text, part) {
  const count = wordsOf(text).length;
  const p = Math.max(0, Math.min(1, part / TYPED));
  return Math.max(1, Math.min(count, Math.ceil(p * count)));
}
