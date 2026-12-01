// What an item of the hero windows does under the pointer (docs/heroes.md section 6): hover shows its card; for the
// screen that plays the hero, a click opens its menu and a drag carries it to a slot or the bag (the slot or the
// bag lights while it is over it). Both send the gear command through `send`; the server decides. A right click
// opens the same menu the left click opens (docs/action-panel.md section 5.2).
//
//   makeGearWiring({controls, cards, menu, slotNames, send(intent, at)}) -> {item(node, item, from), zone(node, id)}
//     from / id: "pack" or a slot; intent: {do, item, slot}

import { itemCard } from "./cards.js";
import { dropIntent } from "./gear.js";

const pointOf = (event) => ({ x: event.clientX || 0, y: event.clientY || 0 });

export function makeGearWiring({ controls, cards, menu, slotNames, send }) {
  let drag = null;

  function wireClick(node, item, from) {
    const open = (event) => {
      if (event.stopPropagation) event.stopPropagation();
      cards.hide();
      menu.open(item, from, slotNames, pointOf(event));
    };
    node.addEventListener("click", open);
    node.addEventListener("contextmenu", (event) => {
      if (event.preventDefault) event.preventDefault(); // never the browser's own menu
      open(event);
    });
  }

  function wireDrag(node, item, from) {
    node.setAttribute("draggable", "true");
    node.addEventListener("dragstart", (event) => {
      drag = { item: item.item, from };
      cards.hide();
      menu.close();
      if (event.dataTransfer) event.dataTransfer.setData("text/plain", item.item);
      node.classList.add("dragging");
    });
    node.addEventListener("dragend", () => {
      drag = null;
      node.classList.remove("dragging");
    });
  }

  function item(node, thing, from) {
    cards.wire(node, itemCard(thing));
    if (!controls) return;
    node.classList.add("usable");
    wireClick(node, thing, from);
    wireDrag(node, thing, from);
  }

  function zone(node, id) {
    if (!controls) return;
    node.dataset.drop = id;
    node.addEventListener("dragover", (event) => {
      if (!drag) return;
      event.preventDefault();
      node.classList.add("over");
    });
    node.addEventListener("dragleave", () => node.classList.remove("over"));
    node.addEventListener("drop", (event) => {
      node.classList.remove("over");
      const intent = dropIntent(drag, id);
      drag = null;
      if (!intent) return;
      event.preventDefault();
      send(intent, pointOf(event));
    });
  }

  return { item, zone };
}
