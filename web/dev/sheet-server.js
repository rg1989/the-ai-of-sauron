// The fake server of web/dev/sheet.html: it answers the gear command (docs/heroes.md section 3) on the hero
// fixtures, roughly as the real one will, so a drag or a menu choice on the dev page shows its result. It is a
// stand-in for looks only: the numbers (AC, attacks) do not change with the gear here.
//
//   makeSheetServer(state, onState(state)) -> post(route, body) -> {ok, error}
//     fight: set server.fight = true to have body armour refused as in a fight

const SLOT_NAMES = { right: "Right hand", left: "Left hand", body: "Armour" };

function sheetOfSeat(state, seatId) {
  const seat = state.seats.find((s) => s.id === seatId);
  const figure = seat && state.figures.find((f) => f.id === seat.hero);
  return figure ? figure.sheet : null;
}

function slotOf(sheet, slot) {
  return sheet.gear.slots.find((s) => s.slot === slot) || null;
}

function takeFromPack(sheet, item) {
  const i = sheet.gear.pack.findIndex((p) => p.item === item);
  return i < 0 ? null : sheet.gear.pack.splice(i, 1)[0];
}

function takeFrom(sheet, item) {
  const packed = takeFromPack(sheet, item);
  if (packed) return packed;
  const held = sheet.gear.slots.find((s) => s.item && s.item.item === item);
  if (!held) return null;
  const thing = held.item;
  held.item = null;
  return thing;
}

function equip(sheet, body, fight) {
  const target = slotOf(sheet, body.slot);
  if (!target) return `There is no ${body.slot} slot.`;
  if (body.slot === "body" && fight) return "Armour takes minutes to change: not in a fight.";
  const known = [...sheet.gear.pack, ...sheet.gear.slots.map((s) => s.item)].find(
    (i) => i && i.item === body.item,
  );
  if (!known) return "That is not in the bag.";
  if (!known.slots.includes(body.slot))
    return `The ${known.name} does not go in the ${SLOT_NAMES[body.slot]}.`;
  const thing = takeFrom(sheet, body.item);
  if (target.item) sheet.gear.pack.push(target.item);
  target.item = thing;
  return null;
}

function stow(sheet, body, fight) {
  const from = slotOf(sheet, body.slot);
  if (!from || !from.item) return "That hand is empty.";
  if (body.slot === "body" && fight) return "Armour takes minutes to change: not in a fight.";
  sheet.gear.pack.push(from.item);
  from.item = null;
  return null;
}

function drop(sheet, body) {
  if (body.slot && stow(sheet, body, false)) return "That hand is empty.";
  return takeFromPack(sheet, body.item) ? null : "That is not carried.";
}

export function makeSheetServer(state, onState) {
  const server = { fight: false, posts: [] };
  server.post = async (route, body) => {
    server.posts.push([route, body]);
    if (route !== "gear") return { ok: false, error: `The dev page has no ${route}.` };
    const sheet = sheetOfSeat(state, body.seat);
    if (!sheet) return { ok: false, error: "That seat is not yours." };
    const run = { equip, stow, drop }[body.do];
    const error = run ? run(sheet, body, server.fight) : `No gear "${body.do}".`;
    if (error) return { ok: false, error };
    state.v += 1;
    onState(state);
    return { ok: true };
  };
  return server;
}
