// A list of menu entries, each a button with its name and a sub line (the title's and the game menu's). One entry
// is marked; Up and Down move the mark round the list, Enter chooses the marked one, a click chooses its own; a
// focused entry is the marked one. The buttons are made again only when the entries change, so a snapshot that
// arrives while the mouse is down keeps the click; the mark stays on its entry, unless a new first entry came
// (Continue, when a game is in play): then the first is marked.
//
//   makeMenuList(root, choose(id)) -> {render(entries), step(dir), pick(), mark(index)}
//     entries: [{id, label, sub}]; dir: +1 down, -1 up

import { make, clear } from "./dom.js";
import { pageSfx } from "../play/sfx.js";

function entryButton(entry, onClick) {
  const node = make("button", { className: "mm", attrs: { type: "button" } }, [
    make("b", { text: entry.label }),
    make("small", { text: entry.sub }),
  ]);
  node.dataset.entry = entry.id;
  node.addEventListener("click", onClick);
  return node;
}

export function makeMenuList(root, choose) {
  let shown = null;
  let ids = [];
  let at = 0;

  function mark(index) {
    const buttons = root.querySelectorAll(".mm");
    if (!buttons.length) return;
    at = (index + buttons.length) % buttons.length;
    buttons.forEach((b, i) => b.classList.toggle("on", i === at));
    buttons[at].focus({ preventScroll: true });
  }

  function render(entries) {
    const key = JSON.stringify(entries);
    if (key === shown) return;
    const before = ids[at];
    const firstBefore = ids[0];
    shown = key;
    ids = entries.map((e) => e.id);
    clear(root);
    entries.forEach((entry, i) => {
      const node = entryButton(entry, () => choose(entry.id, i));
      node.addEventListener("focus", () => mark(i)); // the mark follows the focus ring
      root.append(node);
    });
    const kept = ids.indexOf(before);
    mark(kept >= 0 && ids[0] === firstBefore ? kept : 0); // a new first entry (Continue) takes the mark
  }

  return {
    render,
    mark,
    step(dir) {
      mark(at + dir);
      pageSfx.play("hover"); // the keys sound as the pointer does: a tick on the entry, a click on Enter
    },
    pick() {
      if (!ids.length) return;
      pageSfx.play("click");
      choose(ids[at], at);
    },
  };
}
