// The DM's ready replies above the action panel (docs/action-panel.md section 1): the snapshot's `replies`, 0 to
// 4 short lines the DM suggests, as pill buttons. A click sends the line at once as my selected hero's words
// (the composer's say: exactly like typing it and pressing Send). Disabled while the floor is closed, and in a
// fight when it is not my turn; gone when the list is empty or missing (an old snapshot); none for a watcher.
// The pills are made again only when the lines change, so a state that arrives mid-click keeps the button.
//
//   repliesView(state, meId) -> {lines, enabled, why}
//   makeReplies({root, say(text)}) -> {render(view | null)}

import { make, clear } from "./dom.js";
import { mySeats } from "./seats.js";
import { currentOf } from "./turns.js";

const MOST = 4;

function linesOf(state) {
  const all = Array.isArray(state.replies) ? state.replies : [];
  return all.filter((line) => typeof line === "string" && line.trim()).slice(0, MOST);
}

function notMyTurn(state, meId) {
  if (!state.fight) return "";
  const current = currentOf(state.fight);
  if (mySeats(state, meId).some((seat) => seat.hero === current)) return "";
  const figure = (state.figures || []).find((f) => f.id === current);
  return `${figure ? figure.name : current}'s turn`;
}

export function repliesView(state, meId) {
  if (!state || !mySeats(state, meId).length) return { lines: [], enabled: false, why: "" };
  const floor = state.floor || { open: true };
  const why = floor.open ? notMyTurn(state, meId) : floor.why || "Wait a moment.";
  return { lines: linesOf(state), enabled: !why, why };
}

export function makeReplies({ root, say }) {
  let shown = "";
  let enabled = false;

  function pill(line) {
    const node = make("button", { className: "reply", text: line, attrs: { type: "button" } });
    node.addEventListener("click", () => {
      if (enabled) say(line);
    });
    return node;
  }

  function render(view) {
    const lines = (view && view.lines) || [];
    root.hidden = !lines.length;
    enabled = Boolean(view && view.enabled);
    const key = JSON.stringify(lines);
    if (key !== shown) {
      shown = key;
      clear(root);
      root.append(...lines.map(pill));
    }
    for (const node of root.querySelectorAll(".reply")) {
      node.disabled = !enabled;
      node.title = enabled ? "Say it" : (view && view.why) || "";
    }
  }

  return { render };
}
