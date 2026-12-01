// The DM's style sliders (docs/notes/dm-style.md, game/rules/style.py; owner, 2026-11-23: "add some sliders so I
// could adjust how my DM would behave"): one row a slider from the snapshot's `style` block, its name, a range of its
// steps (0 to its top) and the chosen step's name. The host drags (the name follows at once) and letting go sends
// POST /api/style {slider, level}; anyone else sees the same rows, the ranges locked. The rows are made again only
// when the sliders or the host change, and a state that arrives mid-drag never moves the knob held. No block (the
// menu) hides it. In the lobby it is the "DM style" fold under the difficulty; in Settings > Game, open.
//
//   makeDmStyle({root, post, meId(), host?(), onRefuse(text), onAccept?()}) -> {render(state)}
//     host(): whether this page is the host's (default: the state's host is meId(); Settings passes its own)

import { make, clear } from "./dom.js";
import { isHost } from "./seats.js";

// One slider's row: its name, the range (locked for a guest) and the step's name, which follows the drag at once.
// `hold(id)` while dragging, `pick(id, level)` on letting go.
function rowOf(slider, mine, hold, pick) {
  const input = make("input", {
    attrs: {
      "type": "range",
      "min": "0",
      "max": String(slider.top),
      "step": "1",
      "aria-label": slider.name,
    },
  });
  input.disabled = !mine;
  const step = make("span", { className: "step" });
  const row = { input, step, slider };
  input.addEventListener("input", () => {
    hold(slider.id);
    step.textContent = slider.steps[Number(input.value)] || "";
  });
  input.addEventListener("change", () => pick(slider.id, Number(input.value)));
  row.node = make("label", { className: "slider" }, [
    make("span", { className: "name", text: slider.name }),
    input,
    step,
  ]);
  return row;
}

function show(row, level) {
  row.input.value = String(level);
  row.step.textContent = row.slider.steps[level] || "";
}

export function makeDmStyle({ root, post, meId, host = null, onRefuse, onAccept = () => {} }) {
  const list = make("div", { className: "sliders" });
  root.append(list);
  const rows = new Map(); // slider id -> {input, step, slider, node}
  let shownKey = null;
  let held = null; // the slider being dragged: no state moves its knob

  async function pick(id, level) {
    const answer = await post("style", { slider: id, level });
    held = null;
    if (!answer.ok) onRefuse(answer.error);
    else onAccept();
  }

  function build(sliders, mine) {
    clear(list);
    rows.clear();
    for (const slider of sliders) {
      const row = rowOf(slider, mine, (id) => (held = id), pick);
      rows.set(slider.id, row);
      list.append(row.node);
    }
  }

  function render(state) {
    const block = state && state.style;
    root.hidden = !block;
    if (!block) return;
    const mine = host ? host() : isHost(state, meId());
    const key = JSON.stringify([mine, block.sliders.map((s) => [s.id, s.top])]);
    if (key !== shownKey) {
      build(block.sliders, mine);
      shownKey = key;
    }
    for (const slider of block.sliders) {
      const row = rows.get(slider.id);
      row.slider = slider;
      if (slider.id !== held) show(row, slider.level);
    }
  }

  return { render };
}
