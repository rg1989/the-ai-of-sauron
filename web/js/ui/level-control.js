// A table setting the host chooses among a few levels (docs/SPEC.md 5a, docs/notes/mature.md), from a block of the
// snapshot: {level, levels: [{id, name, about}]}. The host gets a row of buttons, one per level in the server's
// order, the chosen one marked; a click sends the setting's command. Anyone else sees one line, "<Label>: <Name>".
// Both see the chosen level's about line. A snapshot without the block hides the control. The buttons are made
// again only when the levels or the host change, so a state that arrives while the mouse is down on one does not
// lose the click; a new level only moves the mark. The difficulty (ui/difficulty.js) and a mature act's heat
// (ui/heat.js) are two of them.
//
//   makeLevelControl({root, post, meId(), host?(), onRefuse(text, at), onAccept?(), read(state) -> block | null,
//     route, label}) -> {render(state)}
//     host(): whether this page is the host's (default: the state's host is meId(); Settings passes its own)
//   makeLevelNote({show(text), what, label, read}) -> {hello(data), beat(data)}   the calm note "<Label>: <Name>",
//     once for each `what` state beat after the state the page loaded with
//   levelName(block, level) -> name

import { make, clear } from "./dom.js";
import { isHost } from "./seats.js";
import { pointOf } from "./point.js";

export function levelName(block, level) {
  const found = ((block && block.levels) || []).find((l) => l.id === level);
  if (found && found.name) return found.name;
  const id = String(level || "");
  return id.charAt(0).toUpperCase() + id.slice(1);
}

function aboutOf(block) {
  const found = (block.levels || []).find((l) => l.id === block.level);
  return found && found.about ? found.about : "";
}

function levelButton(level, choose) {
  const node = make("button", {
    className: "plain level",
    text: level.name,
    attrs: { "type": "button", "aria-pressed": "false" },
  });
  node.dataset.level = level.id;
  node.addEventListener("click", (event) => choose(level.id, pointOf(event, node)));
  return node;
}

function hostRow(block, choose, label) {
  const levels = make("div", {
    className: "levels",
    attrs: { "role": "group", "aria-label": label },
  });
  for (const level of block.levels || []) levels.append(levelButton(level, choose));
  return make("div", { className: "row" }, [make("span", { className: "label", text: label }), levels]);
}

function guestRow() {
  return make("div", { className: "row" }, [make("span", { className: "line" })]);
}

function markChosen(root, block, label) {
  for (const node of root.querySelectorAll("button")) {
    const on = node.dataset.level === block.level;
    node.classList.toggle("chosen", on);
    node.classList.toggle("gold", on);
    node.classList.toggle("plain", !on);
    node.setAttribute("aria-pressed", on ? "true" : "false");
  }
  const line = root.querySelector(".line");
  if (line) line.textContent = `${label}: ${levelName(block, block.level)}`;
  root.querySelector(".about").textContent = aboutOf(block);
}

export function makeLevelControl(parts) {
  const { root, post, meId, host: hostOf = null, onRefuse, onAccept, read, route, label } = parts;
  let shownKey = null; // what the buttons show now
  let chosenLevel = null;
  let pendingLevel = null; // sent, its answer not back yet

  async function choose(level, at) {
    if (level === chosenLevel || level === pendingLevel) return;
    pendingLevel = level;
    const answer = await post(route, { level });
    if (pendingLevel === level) pendingLevel = null;
    if (!answer.ok) onRefuse(answer.error, at);
    else if (onAccept) onAccept();
  }

  function build(block, host) {
    clear(root);
    root.append(host ? hostRow(block, choose, label) : guestRow());
    root.append(make("p", { className: "about" }));
  }

  function render(state) {
    const block = state ? read(state) : null;
    if (!block || !block.level) {
      root.hidden = true;
      clear(root);
      shownKey = null;
      return;
    }
    const host = hostOf ? Boolean(hostOf()) : isHost(state, meId());
    const levels = (block.levels || []).map((l) => [l.id, l.name]);
    const key = JSON.stringify([levels, host]);
    if (key !== shownKey) {
      shownKey = key;
      build(block, host);
    }
    chosenLevel = block.level;
    markChosen(root, block, label);
    root.hidden = false;
  }

  return { render };
}

export function makeLevelNote({ show, what, label, read }) {
  let lastSeq = -Infinity;

  function hello(data) {
    const seq = data && data.state && data.state.seq;
    if (typeof seq === "number") lastSeq = Math.max(lastSeq, seq);
  }

  function beat(data) {
    if (!data || data.kind !== "state" || data.what !== what) return;
    if (typeof data.seq === "number") {
      if (data.seq <= lastSeq) return;
      lastSeq = data.seq;
    }
    const block = data.state ? read(data.state) : null;
    const level = data.level || (block && block.level);
    if (level) show(`${label}: ${levelName(block, level)}`);
  }

  return { hello, beat };
}
