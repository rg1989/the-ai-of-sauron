// What the action panel shows, pure (docs/action-panel.md section 1), read from the snapshot only. It builds on the
// turn rules (ui/turns.js barView): on my turn in a fight ("turn") the current hero, what is left this turn and
// End turn; in a fight on another's turn, or while the screen still plays another fighter's turn ("wait"), my
// selected hero dimmed with whose turn it is, nothing to click; outside a fight ("calm") my selected seat's hero
// with its entries, no economy, no End turn, and Sneak (docs/sight-and-sneak.md section 5). The common moves always
// show (docs/action-panel.md section 5.5): outside a fight the ones that work there first (Shove), then the ones
// that need a fight, spent with why ("Only in a fight"). Watching (no seat of mine): no panel.
//
//   panelView({latest, shown?, meId, seat?}) -> null | {mode, mine, active, round, current, seat, title, hero,
//     economy, attacks, slots, dash, endTurn, sneak}
//     seat (given): the composer's selected seat; seat (of the view): the seat the hero shown acts with;
//     mode: "turn" | "wait" | "calm"; active: the tiles can be clicked
//     hero     {id, name, portrait, hp, max_hp, ac, marks: [{key, text}]}   ac null when the snapshot has none
//     economy  {action, bonus, moves, speed, slots: [{level, max, left}]} on my turn, else null
//     attacks  ui/attacks.js items (spent by the fight on my turn; else only when none is left)
//     current  the hero whose entries show (the choice of ui/attacks.js is kept per hero)
//     sneak    {seat, on} outside a fight (on: the hero's `sneaking`), else null; a sneaking hero's marks say so

import { attackItems } from "./attacks.js";
import { barView } from "./turns.js";
import { mySeats, pickSeat, portraitOf } from "./seats.js";
import { sneakMarks } from "./sneak.js";

const MARK_WORDS = { dodging: "Dodging", disengaged: "Disengaged", hidden: "Hidden", helped: "Helped" };

function figureOf(state, id) {
  return (state.figures || []).find((f) => f.id === id) || null;
}

function castingOf(figure) {
  return (figure && figure.sheet && figure.sheet.spellcasting) || null;
}

function concentration(figure) {
  const casting = castingOf(figure);
  const id = casting && casting.concentrating;
  if (!id) return [];
  const all = [...(casting.cantrips || []), ...(casting.prepared || []), ...(casting.known || [])];
  const spell = all.find((one) => one.id === id);
  return [{ key: "conc", text: `Concentrating on ${spell ? spell.name : id}` }];
}

function marksOf(figure) {
  const moves = (figure.marks || []).filter((key) => MARK_WORDS[key]);
  return [
    ...moves.map((key) => ({ key, text: MARK_WORDS[key] })),
    ...concentration(figure),
    ...sneakMarks(figure),
  ];
}

function heroOf(state, figure) {
  return {
    id: figure.id,
    name: figure.name,
    portrait: portraitOf(figure.id, state),
    hp: figure.hp ?? null,
    max_hp: figure.max_hp ?? null,
    ac: figure.ac ?? null,
    marks: marksOf(figure),
  };
}

// A rogue's walk past its movement takes the Dash (the server does it); once the server sends the Cunning Action
// moves as entries, they say it and the old note goes.
function dashOf(bar) {
  if (!bar.dash || bar.attacks.some((item) => item.id === "cunning-dash")) return null;
  return bar.dash;
}

function onMyTurn(state, bar) {
  const figure = figureOf(state, bar.current);
  return {
    mode: "turn",
    mine: true,
    active: true,
    round: bar.round,
    current: bar.current,
    seat: bar.endTurn ? bar.endTurn.seat : null,
    title: bar.title,
    hero: heroOf(state, figure),
    economy: { action: bar.action, bonus: bar.bonus, moves: bar.moves, speed: bar.speed, slots: bar.slots },
    attacks: bar.attacks,
    slots: bar.slots,
    dash: dashOf(bar),
    endTurn: bar.endTurn,
    sneak: null,
  };
}

// Outside a fight the common moves that work there come first (Shove), then the ones that need a fight (dim).
function calmOrder(items) {
  const common = items.filter((item) => item.group === "common");
  const rest = items.filter((item) => item.group !== "common");
  const usable = common.filter((item) => !item.spent);
  const dim = common.filter((item) => item.spent);
  return [...rest, ...usable, ...dim];
}

function ofMySeat(state, meId, seat, mode, title, round) {
  const seatId = pickSeat(state, meId, seat);
  const mine = mySeats(state, meId).find((s) => s.id === seatId);
  const figure = mine && figureOf(state, mine.hero);
  if (!figure) return null;
  const calm = mode === "calm";
  const items = attackItems(figure, null, { calm });
  return {
    mode,
    mine: false,
    active: calm,
    round,
    current: figure.id,
    seat: seatId,
    title,
    hero: heroOf(state, figure),
    economy: null,
    attacks: calm ? calmOrder(items) : items,
    slots: (castingOf(figure) && castingOf(figure).slots) || [],
    dash: null,
    endTurn: null,
    sneak: calm ? { seat: seatId, on: Boolean(figure.sneaking) } : null,
  };
}

export function panelView({ latest, shown = latest, meId, seat = null }) {
  if (!latest || !mySeats(latest, meId).length) return null;
  if (!latest.fight) return ofMySeat(latest, meId, seat, "calm", "", null);
  const bar = barView(latest, shown || latest, meId);
  if (bar && bar.mine) return onMyTurn(latest, bar);
  return ofMySeat(latest, meId, seat, "wait", bar ? bar.title : "", latest.fight.round);
}
