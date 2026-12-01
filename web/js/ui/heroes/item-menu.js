// The item menu of the hero windows (docs/heroes.md section 6): a click on an item opens its menu at the pointer,
// built from the item's "slots" and where it is (gear.js choicesFor): Equip, Stow, Drop. A click on a choice
// sends it; a click elsewhere or Esc closes the menu. Only the screen that plays the hero gets a menu.
//
//   makeItemMenu(root, choose(choice, at)) -> {open(item, from, slotNames, at), close(), isOpen()}
//     choice: {do, item, slot, label}; at: {x, y} (the pointer)

import { make, clear } from "../dom.js";
import { choicesFor } from "./gear.js";

const WIDTH = 220;
const view = () => ({ w: globalThis.innerWidth || 1440, h: globalThis.innerHeight || 900 });

function placeAt(root, at) {
  const height = root.offsetHeight || 140;
  const { w, h } = view();
  root.style.left = `${Math.round(Math.max(8, Math.min(w - WIDTH - 8, at.x)))}px`;
  root.style.top = `${Math.round(Math.max(8, Math.min(h - height - 8, at.y)))}px`;
}

export function makeItemMenu(root, choose) {
  root.hidden = true;

  function close() {
    root.hidden = true;
    clear(root);
  }

  function button(choice, at) {
    const node = make("button", {
      className: `plain ${choice.do}`,
      text: choice.label,
      attrs: { type: "button" },
    });
    node.addEventListener("click", (event) => {
      if (event.stopPropagation) event.stopPropagation();
      close();
      choose(choice, at);
    });
    return node;
  }

  function open(item, from, slotNames, at) {
    clear(root);
    root.append(make("h5", { text: item.name }));
    for (const choice of choicesFor(item, from, slotNames)) {
      root.append(button({ ...choice, item: item.item }, at));
    }
    root.hidden = false;
    placeAt(root, at);
  }

  return { open, close, isOpen: () => !root.hidden };
}
