// The fake server of web/dev/heroes-play.html: the gear command as web/dev/sheet-server.js answers it, and the
// second round's commands (docs/heroes.md section 3) roughly as the real server will: rest, hit_die, prepare,
// level, attack (the action panel's use of an entry, the common moves too: docs/action-panel.md), say (the
// composer and the ready replies), end_turn, sneak (docs/sight-and-sneak.md section 2: outside a fight only). A
// stand-in for looks only: it changes the snapshot enough to show the
// result, not by every rule.
//
//   makePlayServer(state, onState(state)) -> {post(route, body) -> {ok, error}, posts[], refuse}
//     refuse: set server.refuse = "<sentence>" to have the next command refused with it

import { makeSheetServer } from "./sheet-server.js";

function heroOfSeat(state, seatId) {
  const seat = state.seats.find((s) => s.id === seatId);
  return seat ? state.figures.find((f) => f.id === seat.hero) : null;
}

// The common moves on the fake board: Dash adds the speed to the squares left, the others put their mark on.
const MARKS = { dodge: "dodging", disengage: "disengaged", hide: "hidden" };

function moveOf(state, hero, id) {
  const what = id.replace(/^cunning-/, "");
  if (what === "dash") state.fight.move_left += state.fight.speed;
  if (MARKS[what]) hero.marks = [...new Set([...(hero.marks || []), MARKS[what]])];
}

const ROUTES = {
  rest(state, body) {
    if (state.fight) return "Not in a fight.";
    if (!["short", "long"].includes(body.kind)) return "A rest is short or long.";
    state.rest = body.kind;
    if (body.kind === "long") for (const f of state.figures) f.sheet.hp = f.sheet.max_hp;
    return null;
  },
  hit_die(state, body) {
    const hero = heroOfSeat(state, body.seat);
    if (state.rest !== "short") return "Hit Dice are spent on a short rest.";
    const dice = hero.sheet.hit_dice;
    if (!dice.left) return `${hero.name} has no Hit Dice left.`;
    dice.left -= 1;
    hero.sheet.hp = Math.min(hero.sheet.max_hp, hero.sheet.hp + Math.ceil(dice.die / 2) + 2);
    hero.hp = hero.sheet.hp;
    return null;
  },
  prepare(state, body) {
    const casting = heroOfSeat(state, body.seat).sheet.spellcasting;
    if (state.rest !== "long") return "Prepared spells change after a long rest.";
    const all = [...casting.prepared, ...casting.known];
    casting.prepared = all.filter((spell) => body.spells.includes(spell.id));
    casting.known = all.filter((spell) => !body.spells.includes(spell.id));
    return null;
  },
  level(state, body) {
    const hero = heroOfSeat(state, body.seat);
    if (!hero.sheet.pending) return "Nothing waits to be chosen.";
    hero.sheet.level = hero.sheet.pending.level;
    hero.sheet.pending = null;
    return null;
  },
  attack(state, body) {
    if (!state.fight) return null;
    const hero = heroOfSeat(state, body.seat);
    const entry = hero.attacks.find((a) => a.id === body.attack);
    if (entry && entry.left) entry.left -= 1;
    if (entry && entry.group === "common") moveOf(state, hero, entry.id);
    if (entry && entry.cost === "free") return null;
    state.fight[entry && entry.cost === "bonus" ? "bonus_used" : "action_used"] = true;
    return null;
  },
  say(state, body) {
    state.said = [...(state.said || []), [body.seat, body.text]];
    state.replies = [];
    return null;
  },
  end_turn() {
    return null;
  },
  sneak(state, body) {
    if (state.fight) return "Not in a fight: a fight is no time to sneak.";
    heroOfSeat(state, body.seat).sneaking = Boolean(body.on);
    return null;
  },
};

export function makePlayServer(state, onState) {
  const gear = makeSheetServer(state, onState);
  const server = { posts: gear.posts, refuse: null };
  server.post = async (route, body) => {
    if (route === "gear") return gear.post(route, body);
    server.posts.push([route, body]);
    const error = server.refuse || (ROUTES[route] ? ROUTES[route](state, body) : `No ${route} here.`);
    server.refuse = null;
    if (error) return { ok: false, error };
    state.v += 1;
    onState(state);
    return { ok: true };
  };
  return server;
}
