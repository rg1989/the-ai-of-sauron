// The turn rules of the screen, pure: what the initiative strip and the turn bar say, read from the snapshot only.
// Outside a fight (state.fight null) there are no turns at all. In a fight the current figure is fight.current;
// it is "mine" when its seat is played by this screen's player (played_by, so a host covering an away seat gets
// it too). End turn is offered the whole time it is my turn, whatever the floor says: the server decides.
//
//   turnView(state, meId) -> null | {round, strip[], current, mine, title, action, bonus, moves, speed, endTurn,
//     attacks}   action, bonus: "ready" | "used" (fight.action_used, fight.bonus_used) on my turn, else null
//   barView(latest, shown, meId) -> the turn bar's view: the newest turn (with its controls) while the screen shows
//     the same fighter; while the screen still plays another fighter's turn, that one's name and no controls; no
//     bar while the shown state has no fight (a cutscene before the fight it opens: play-2 finding 4)
//   currentOf(fight) -> the id of the figure whose turn it is (fight.current, else order[at])
//     strip[]  {id, name, side, current, mine, gone, down, hero, model}   hero: a seat plays it
//     endTurn  {seat} on my turn, else null
//     attacks  the current hero's entries on my turn (ui/attacks.js attackItems, spent by the fight), else []
//     slots    the current hero's spell slots on my turn (sheet.spellcasting.slots, [] for none)
//     dash     {squares, spent} on my turn when the hero has Cunning Action (a walk past its movement is the Dash,
//              which takes the bonus action: the server does it), else null

import { attackItems } from "./attacks.js";

function figureOf(state, id) {
  return (state.figures || []).find((f) => f.id === id) || null;
}

function seatOfHero(state, heroId) {
  return (state.seats || []).find((s) => s.hero === heroId) || null;
}

function playedByMe(state, heroId, meId) {
  const seat = seatOfHero(state, heroId);
  return Boolean(seat && meId && seat.played_by === meId);
}

// A figure that has left the board (caught, fled) keeps its place by id: "nib" reads "Nib".
function nameFromId(id) {
  return id
    .split("-")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

function stripOf(state, fight, meId) {
  return fight.order.map((id, index) => {
    const figure = figureOf(state, id);
    return {
      id,
      name: figure ? figure.name : nameFromId(id),
      side: figure ? figure.side : "foe",
      current: index === fight.at,
      mine: playedByMe(state, id, meId),
      gone: !figure,
      down: Boolean(figure && figure.hp <= 0),
      hero: Boolean(seatOfHero(state, id)),
      model: figure ? figure.model || null : null,
      portrait: (state.portraits && state.portraits[id]) || null, // a hero's own (ui/seats.js portraitOf)
    };
  });
}

function dashOf(figure, fight) {
  const features = (figure && figure.sheet && figure.sheet.features) || [];
  if (!features.some((f) => f.id === "cunning-action" && f.play !== false)) return null;
  return { squares: fight.speed, spent: Boolean(fight.bonus_used) };
}

export function currentOf(fight) {
  return fight.current ?? fight.order[fight.at] ?? null;
}

export function turnView(state, meId) {
  const fight = state && state.fight;
  if (!fight) return null;
  const current = currentOf(fight);
  const figure = figureOf(state, current);
  const name = figure ? figure.name : current;
  const mine = playedByMe(state, current, meId);
  const view = {
    round: fight.round,
    strip: stripOf(state, fight, meId),
    current,
    mine,
    title: mine ? `Your turn: ${name}` : `${name}'s turn`,
    action: null,
    bonus: null,
    moves: null,
    speed: null,
    endTurn: null,
    attacks: [],
    slots: [],
    dash: null,
  };
  if (!mine) return view;
  view.dash = dashOf(figure, fight);
  view.slots = (figure && figure.sheet && figure.sheet.spellcasting && figure.sheet.spellcasting.slots) || [];
  view.attacks = attackItems(figure, fight);
  view.action = fight.action_used ? "used" : "ready";
  view.bonus = fight.bonus_used ? "used" : "ready";
  view.moves = fight.move_left;
  view.speed = fight.speed;
  view.endTurn = { seat: seatOfHero(state, current).id };
  return view;
}

export function barView(latest, shown, meId) {
  const now = turnView(latest, meId);
  const seen = turnView(shown, meId);
  if (!now || !seen) return null;
  if (now.current === seen.current) return now;
  const name = seen.title.replace(/^Your turn: /, "").replace(/'s turn$/, "");
  return {
    ...seen,
    mine: false,
    title: `${name}'s turn`,
    action: null,
    bonus: null,
    moves: null,
    endTurn: null,
    attacks: [],
    slots: [],
    dash: null,
  };
}
