// Seats, read from the snapshot as it is: which are mine (played_by is me), who is host, the party cards and the
// lobby's hero cards. Pure: no DOM. The screen never decides who owns what; it only finds itself in the snapshot.
//
//   mySeats(state, meId) -> seats[]           isHost(state, meId) -> bool
//   partyCards(state, meId) -> cards[]        lobbyCards(state, meId) -> cards[]
//   pickSeat(state, meId, chosen) -> seat id | null   the seat this screen acts with
//   portraitOf(heroId, state?) -> url         a HUD picture only, never on the board: the snapshot's `portraits`
//                                             names it (the hero's own file), else today's folder

import { marksOf } from "./effect-marks.js";
import { currentOf } from "./turns.js";
import { sneakCardMarks } from "./sneak.js";
import { jinxMarks } from "./moods.js";

const PORTRAITS = "/art/portraits/runaway-bestiary"; // a hero that names no portrait of its own (an old server)

export function portraitOf(heroId, state = null) {
  const named = state && state.portraits && state.portraits[heroId];
  return named || `${PORTRAITS}/${heroId}.jpg`;
}

export function mySeats(state, meId) {
  if (!state || !meId) return [];
  return (state.seats || []).filter((s) => s.played_by === meId);
}

export function isHost(state, meId) {
  return Boolean(state && meId && state.host === meId);
}

function healthOf(figure) {
  if (!figure || !figure.max_hp) return null;
  return Math.max(0, Math.min(1, figure.hp / figure.max_hp));
}

function heldItems(figure) {
  if (!figure || !figure.holds) return [];
  return ["right", "left"]
    .map((hand) => figure.holds[hand])
    .filter(Boolean)
    .map((held) => held.item);
}

function cardOf(state, seat, meId) {
  const figure = (state.figures || []).find((f) => f.id === seat.hero) || null;
  return {
    id: seat.hero,
    seat: seat.id,
    name: figure ? figure.name : seat.hero,
    portrait: portraitOf(seat.hero, state),
    health: healthOf(figure),
    hp: figure ? figure.hp : null,
    max_hp: figure ? figure.max_hp : null,
    holds: heldItems(figure),
    marks: [...marksOf(figure, state), ...sneakCardMarks(figure), ...jinxMarks(seat)], // "Sneaking", "Bad luck"
    mood: seat.mood || "calm", // the DM's patience with its player (ui/moods.js)
    down: Boolean(figure && figure.down),
    mine: seat.played_by === meId,
    owner: seat.owner_name || "",
    away: seat.online === false,
    covered: Boolean(seat.played_by && seat.owner && seat.played_by !== seat.owner),
  };
}

export function partyCards(state, meId) {
  if (!state) return [];
  const seats = [...(state.seats || [])].sort((a, b) => a.id - b.id);
  return seats.map((seat) => cardOf(state, seat, meId));
}

function mySeatFor(state, heroId, meId) {
  const seat = (state.seats || []).find((s) => s.hero === heroId && s.owner === meId);
  return seat ? seat.id : null;
}

export function lobbyCards(state, meId) {
  if (!state) return [];
  return (state.ready || []).map((hero) => ({
    id: hero.id,
    name: hero.name,
    line: [hero.species, hero.class].filter(Boolean).join(" "),
    portrait: portraitOf(hero.id, state),
    taken_by: hero.taken_by || null,
    hero_name: hero.hero_name || "", // my own name for it (ui/lobby.js nameBox)
    mySeat: mySeatFor(state, hero.id, meId),
  }));
}

function currentSeat(state, mine) {
  const fight = state.fight;
  if (!fight) return null;
  const current = currentOf(fight);
  const seat = mine.find((s) => s.hero === current);
  return seat ? seat.id : null;
}

export function pickSeat(state, meId, chosen) {
  const mine = mySeats(state, meId);
  if (!mine.length) return null;
  const turn = currentSeat(state, mine);
  if (turn !== null) return turn;
  if (mine.some((s) => s.id === chosen)) return chosen;
  return mine[0].id;
}
