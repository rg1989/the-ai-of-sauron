// The story log, a drawer on the right: every line as it is played (so the log never runs ahead of the
// subtitles), speaker names in colour, players' own lines in blue. The hello's last lines fill it on connect. At
// its top the quests the party knows (ui/quest-list.js), from the latest state; its button glows while a newly
// pinned quest waits to be read (ui/quest-fresh.js), until the drawer opens. `peek`, when given, gets the same lines:
// the backlog, faint above the composer while the pointer rests there (css/deck.css; owner, 2026-11-23).
//
//   makeLog({list, button, close, peek?}) -> {fill(lines, kindOf), add(beat, kind), toggle(open?), render(state)}

import { shownText } from "./spoken.js";
import { make, clear } from "./dom.js";
import { speakerColour } from "./colours.js";
import { makeQuestList } from "./quest-list.js";
import { makeQuestFresh } from "./quest-fresh.js";

const KEEP = 200;

export function makeLog({ list, button, close, peek = null }) {
  let lastSeq = -Infinity;
  const questsBox = make("section", { className: "quests", attrs: { "aria-label": "Quests" } });
  list.before(questsBox);
  const quests = makeQuestList(questsBox);
  const fresh = makeQuestFresh(button);

  function entry(line, kind) {
    const by = kind === "narrator" ? null : line.name || line.by;
    const name = by
      ? make("span", { className: "by", text: by, style: { color: speakerColour(line.by, kind) } })
      : null;
    return make("li", { className: kind }, [
      name,
      make("span", { className: "said", text: shownText(line.text) }),
    ]);
  }

  function append(line, kind) {
    if (typeof line.seq === "number") {
      if (line.seq <= lastSeq) return;
      lastSeq = line.seq;
    }
    const nearBottom = list.scrollHeight - list.scrollTop - list.clientHeight < 60;
    for (const box of peek ? [list, peek] : [list]) {
      box.append(entry(line, kind));
      while (box.children.length > KEEP) box.firstChild.remove();
    }
    if (nearBottom) list.scrollTop = list.scrollHeight;
  }

  function fill(lines, kindOf) {
    clear(list);
    if (peek) clear(peek);
    lastSeq = -Infinity;
    for (const line of lines || []) append(line, kindOf(line.by));
    list.scrollTop = list.scrollHeight;
  }

  function toggle(open) {
    const on = document.body.classList.toggle("log-open", open);
    if (on) list.scrollTop = list.scrollHeight;
    if (on) fresh.seen();
  }

  button.addEventListener("click", () => toggle());
  close.addEventListener("click", () => toggle(false));
  function render(state) {
    quests.render(state);
    fresh.render(state);
  }

  return { fill, add: append, toggle, render };
}
