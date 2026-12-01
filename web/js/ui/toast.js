// Short notes that go by themselves: a refusal's reason at the pointer, or a note at the top of the screen.
//
//   toast(text, {at: {x, y}, calm, ms})
// One note at the pointer at a time: a new one takes the place of the last (owner, 2026-11-22: clicking a lot piled
// up "The server does not answer."); a note at the top is not shown twice at once. While the connection is lost the
// offline cover says it all (ui/offline.js, body.offline): no notes.

import { byId, make } from "./dom.js";

const SHOW_MS = 4200; // play-1: a refusal at 2.6 s went by before it was read
const FADE_MS = 300;

let atPointer = null; // the note at the pointer showing now

// Whether this note may show: not while the connection is lost, not a top note already showing; a note at the
// pointer takes the place of the last one.
function mayShow(root, text, options) {
  if (!text || document.body.classList.contains("offline")) return false;
  if (options.at) {
    if (atPointer) atPointer.remove();
    return true;
  }
  return ![...root.children].some((n) => n.classList.contains("top") && n.textContent === text);
}

function place(note, at) {
  note.style.left = `${Math.max(180, Math.min(innerWidth - 180, at.x))}px`;
  note.style.top = `${Math.max(60, at.y)}px`;
}

export function toast(text, options = {}) {
  const root = byId("toasts");
  if (!mayShow(root, text, options)) return;
  const note = make("div", { className: "toast", text });
  if (options.calm) note.classList.add("calm");
  if (options.at) place(note, options.at);
  else note.classList.add("top");
  root.append(note);
  if (options.at) atPointer = note;
  setTimeout(() => note.classList.add("out"), options.ms || SHOW_MS);
  setTimeout(() => note.remove(), (options.ms || SHOW_MS) + FADE_MS);
}
