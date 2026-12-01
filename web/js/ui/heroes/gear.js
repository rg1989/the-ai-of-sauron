// The gear choices of an item, pure (docs/heroes.md sections 3 and 6). The item menu is built from the item's
// "slots" (where the server says this hero may put it now) and where it is now ("pack" or a slot); a drag
// between the slots and the bag means the same command. The window never decides whether a change works: it
// sends the command and the server answers.
//
//   choicesFor(item, from, slotNames) -> [{do, slot, label}]   slotNames: {slot: "Right hand"} (gear.slots names)
//   dropIntent(drag, zone) -> {do, item, slot} | null          drag: {item, from}; zone: "pack" or a slot
//   gearBody(seat, choice) -> {seat, do, item, slot?}          the body of POST /api/gear

function placeWords(slot, slotNames) {
  const name = slotNames[slot] || slot;
  return name.toLowerCase();
}

function equipLabel(item, slot, slotNames) {
  if (item.kind === "armour") return "Wear";
  return `Equip in the ${placeWords(slot, slotNames)}`;
}

function packChoices(item, slotNames) {
  const equip = (item.slots || []).map((slot) => ({
    do: "equip",
    slot,
    label: equipLabel(item, slot, slotNames),
  }));
  return [...equip, { do: "drop", slot: null, label: "Drop" }];
}

function slotChoices(item, from, slotNames) {
  const stow = { do: "stow", slot: from, label: item.kind === "armour" ? "Take off" : "Stow in the bag" };
  const moves = (item.slots || [])
    .filter((slot) => slot !== from)
    .map((slot) => ({ do: "equip", slot, label: equipLabel(item, slot, slotNames) }));
  return [stow, ...moves, { do: "drop", slot: from, label: "Drop" }];
}

export function choicesFor(item, from, slotNames) {
  return from === "pack" ? packChoices(item, slotNames) : slotChoices(item, from, slotNames);
}

export function dropIntent(drag, zone) {
  if (!drag || !zone || drag.from === zone) return null;
  if (zone === "pack") return { do: "stow", item: drag.item, slot: drag.from };
  return { do: "equip", item: drag.item, slot: zone };
}

export function gearBody(seat, choice) {
  const body = { seat, do: choice.do, item: choice.item };
  if (choice.slot) body.slot = choice.slot;
  return body;
}
