// Who may change a hero, read from the snapshot as it is (docs/heroes.md section 6). Everybody may open any
// hero's sheet; the controls are for the screen that plays the hero's seat: its own player, or the host covering
// an away player (played_by is then the host). Pure: no DOM.
//
//   heroSeat(state, heroId, meId) -> seat id | null      the seat this screen changes the hero with
//   heroFigure(state, heroId) -> figure | null           the hero's figure, when it carries a sheet
//   partyHeroes(state) -> [hero ids]                     in seat order
//   openerHero(state, meId, seatId) -> hero id | null    the hero C and I open: the seat this screen acts with,
//                                                        else my first seat, else the first hero of the party

function seatsOf(state) {
  return [...((state && state.seats) || [])].sort((a, b) => a.id - b.id);
}

export function heroSeat(state, heroId, meId) {
  if (!meId) return null;
  const seat = seatsOf(state).find((s) => s.hero === heroId && s.played_by === meId);
  return seat ? seat.id : null;
}

export function heroFigure(state, heroId) {
  const figure = ((state && state.figures) || []).find((f) => f.id === heroId);
  return figure && figure.sheet ? figure : null;
}

export function partyHeroes(state) {
  return seatsOf(state).map((s) => s.hero);
}

export function openerHero(state, meId, seatId) {
  const seats = seatsOf(state);
  const acting = seats.find((s) => s.id === seatId);
  if (acting) return acting.hero;
  const mine = seats.find((s) => meId && s.played_by === meId);
  if (mine) return mine.hero;
  return seats.length ? seats[0].hero : null;
}
