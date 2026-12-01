// The generic picker on screen (picks.js holds its rules): one section a pick, with its label, its text and how far
// it is; a count pick's options are cards to switch on and off, a points pick's options are rows with − and +. The
// level-up card, the sheet's Level up and the prepared-spell picker all use it. It is built once: a choice changes
// only the state of its cards and rows, so the scroll and the focus stay where the player left them. An option the
// board cannot run yet ("(not in play yet)" in its text) is dimmed and tagged.
//
//   makePicker(root, picks, answers, onChange(answers)) -> {answers(), done()}

import { make, clear } from "../dom.js";
import { allDone, optionWords, pickDone, progress, shift, toggle } from "./picks.js";

function optionCard(option, choose) {
  const words = optionWords(option);
  const name = make("b", {}, [
    make("span", { text: option.name }),
    words.later ? make("span", { className: "tag later", text: "not in play yet" }) : null,
  ]);
  const card = make("button", { className: "pk-opt", attrs: { type: "button", title: words.text } }, [
    name,
    words.text ? make("small", { text: words.text }) : null,
  ]);
  card.classList.toggle("later", words.later);
  card.addEventListener("click", choose);
  return {
    node: card,
    show(on) {
      card.classList.toggle("on", on);
      card.setAttribute("aria-pressed", String(on));
    },
  };
}

function pointsRow(option, step) {
  const less = make("button", { className: "plain pk-step", text: "−", attrs: { type: "button" } });
  const more = make("button", { className: "plain pk-step", text: "+", attrs: { type: "button" } });
  const count = make("span", { className: "pk-n" });
  less.addEventListener("click", () => step(-1));
  more.addEventListener("click", () => step(1));
  const row = make("div", { className: "pk-row" }, [
    make("b", { text: option.name }),
    make("small", { text: option.text || "" }),
    less,
    count,
    more,
  ]);
  return {
    node: row,
    show(n) {
      less.disabled = !n;
      count.textContent = n ? `+${n}` : "0";
      row.classList.toggle("on", n > 0);
    },
  };
}

function pickSection(pick, now, change) {
  const points = typeof pick.points === "number";
  const state = make("span", { className: "pk-progress" });
  const head = make("div", { className: "pk-head" }, [make("h5", { text: pick.label }), state]);
  const parts = pick.options.map((option) =>
    points
      ? pointsRow(option, (step) => change(shift(pick, now(), option.id, step)))
      : optionCard(option, () => change(toggle(pick, now(), option.id))),
  );
  const body = make(
    "div",
    { className: points ? "pk-rows" : "pk-opts" },
    parts.map((part) => part.node),
  );
  const text = pick.text ? make("p", { className: "pk-text", text: pick.text }) : null;
  function show(answer) {
    state.textContent = progress(pick, answer);
    head.classList.toggle("done", pickDone(pick, answer));
    pick.options.forEach((option, i) => {
      parts[i].show(points ? (answer || {})[option.id] || 0 : (answer || []).includes(option.id));
    });
  }
  return { node: make("section", { className: "pk-pick" }, [head, text, body]), show };
}

export function makePicker(root, picks, answers, onChange = () => {}) {
  let now = answers;
  clear(root);
  for (const pick of picks) {
    const change = (answer) => {
      now = { ...now, [pick.id]: answer };
      section.show(answer);
      onChange(now);
    };
    const section = pickSection(pick, () => now[pick.id], change);
    section.show(now[pick.id]);
    root.append(section.node);
  }
  return { answers: () => now, done: () => allDone(picks, now) };
}
