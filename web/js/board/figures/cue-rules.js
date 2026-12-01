// The rules of the board's cues (docs/contracts.md section 3), pure: no three.js and no DOM. A cue beat names
// its figure (`who`) and carries the snapshot after it (`state`); what changed between the figure as the
// board shows it and the figure in that state tells a cue which hand let go and which hand took something.
//
//   CUES                                  the cues the board plays (the list of cues.json)
//   checkBeat(beat)                       throws on a beat the board cannot play (not a cue, unknown, nobody)
//   whoList(beat) -> [ids]                `who` is one id or a list (the party travels together), the figures of
//                                         a walk's `moves`, or a chat's two
//   movesOf(beat) -> [{who, path}]        a walk's moves: several figures walking at the same time, or its one
//   paceOf(beat, move) -> 1 | SNEAK_PACE  a sneaking walk plays slower (docs/sight-and-sneak.md section 2)
//   lateOf(beat, move) -> ms              a follower's walk starts this long after its hero's
//   targetOf(beat) -> id | null           the other figure: the attack's target, or whom it gives to
//   slotsGone(before, after) -> [slots]   the slots whose item left (holds: {right, left})
//   slotsCame(before, after) -> [slots]   the slots that took a new item
//   droppedSlot(before, after, ground) -> slot | null   the hand that let go of that ground item's item
//   receivedSlot(before, after, item) -> slot | null    the hand that now holds that item
//   gaveSlot(before, after, item) -> slot | null        the giver's hand that let go of it (null: the server
//                                                       gave it from a pack or a person's stock)
//   givenHeld(item, takerBefore, takerAfter, packs?) -> {item, skin?} | null   what is handed over: what the
//                                                       taker now holds of it, else the item (into a hero's pack)
//                                                       with its skin from packs {takerBefore, takerAfter, giver}
//   equipMoves(before, after) -> {gone, came, worn}     an equip (docs/heroes.md section 4): the hands whose item
//                                                       left, the hands that took one, whether the worn changed
//   figureIn(state, id), groundIn(state, id) -> the snapshot's figure or ground item, or null
//   leaves(cue) -> true when the cue takes the figure off the board (flee, burst, slain, rested, fade, travel)

export const CUES = [
  "walk",
  "attack",
  "hit",
  "miss",
  "heal",
  "rise",
  "down",
  "drop",
  "pick_up",
  "give",
  "flee",
  "burst",
  "slain",
  "rested",
  "fade",
  "spawn",
  "travel",
  "emote",
  "equip",
  "level_up",
  "feature",
  "join_party",
  "leave_party",
  "turn",
  "chat",
];
const LEAVING = new Set(["flee", "burst", "slain", "rested", "fade", "travel"]);
const ORDER = ["right", "left", "head", "back", "belt"];

export function whoList(beat) {
  if (beat.cue === "chat") return [beat.who, beat.with].filter(Boolean);
  if (Array.isArray(beat.moves)) return beat.moves.map((move) => move.who);
  if (Array.isArray(beat.who)) return beat.who;
  return beat.who ? [beat.who] : [];
}

export function movesOf(beat) {
  if (Array.isArray(beat.moves)) return beat.moves;
  return beat.who ? [{ who: beat.who, path: beat.path }] : [];
}

// A sneaking hero's walk plays slower (docs/sight-and-sneak.md section 2): its walk cue carries "sneak": true; in a
// walk of several figures a move's own `sneak` decides for that one.
export const SNEAK_PACE = 0.55;

export function paceOf(beat, move) {
  const led = move.follows && movesOf(beat).find((other) => other.who === move.follows);
  if (led) return paceOf(beat, led); // a follower keeps its hero's pace, or it would run through a sneaking hero
  const sneak = typeof move.sneak === "boolean" ? move.sneak : beat.sneak === true;
  return sneak ? SNEAK_PACE : 1;
}

// A follower (its move carries "follows": its hero) starts a beat after the hero, each follower a little later
// than the one before: it answers the hero's walk instead of moving as one with it.
export const FOLLOW_LATE = 320; // ms
export const FOLLOW_GAP = 140; // ms more for each next follower

export function lateOf(beat, move) {
  if (!move.follows) return 0;
  const followers = movesOf(beat).filter((other) => other.follows);
  return FOLLOW_LATE + FOLLOW_GAP * Math.max(0, followers.indexOf(move));
}

export function checkBeat(beat) {
  if (beat?.kind !== "cue" || !CUES.includes(beat.cue)) {
    throw new Error(`the board plays no cue "${beat?.cue}" (kind ${beat?.kind})`);
  }
  if (beat.cue !== "turn" && !whoList(beat).length) throw new Error(`a ${beat.cue} cue needs a who`);
}

export function targetOf(beat) {
  return beat.target || beat.to || null;
}

const same = (a, b) => !!a && !!b && a.item === b.item && (a.skin ?? null) === (b.skin ?? null);
const slotsOf = (holds) => ORDER.filter((slot) => holds?.[slot]);

export function slotsGone(before, after) {
  return slotsOf(before).filter((slot) => !same(before[slot], after?.[slot]));
}

export function slotsCame(before, after) {
  return slotsOf(after).filter((slot) => !same(before?.[slot], after[slot]));
}

const matches = (held, ground) => held.item === ground.item && (!ground.skin || held.skin === ground.skin);

export function droppedSlot(before, after, ground) {
  return slotsGone(before, after).find((slot) => matches(before[slot], ground)) || null;
}

export function receivedSlot(before, after, item) {
  return slotsCame(before, after).find((slot) => after[slot].item === item) || null;
}

export function gaveSlot(before, after, item) {
  return slotsGone(before, after).find((slot) => !item || before[slot].item === item) || null;
}

// The skin of a thing that went into a pack: the taker's new pack entry of that item, else the giver's own.
function packedSkin(item, packs) {
  const skinsOf = (pack) => (pack || []).filter((p) => p.item === item && p.skin).map((p) => p.skin);
  const before = skinsOf(packs.takerBefore);
  const added = skinsOf(packs.takerAfter).find((skin) => {
    const at = before.indexOf(skin);
    if (at < 0) return true;
    before.splice(at, 1);
    return false;
  });
  return added || skinsOf(packs.giver)[0] || null;
}

export function givenHeld(item, takerBefore, takerAfter, packs = {}) {
  const came = slotsCame(takerBefore, takerAfter);
  const slot = item ? came.find((s) => takerAfter[s].item === item) : came[0];
  if (slot) return { item: takerAfter[slot].item, skin: takerAfter[slot].skin };
  if (!item) return null;
  const skin = packedSkin(item, packs);
  return skin ? { item, skin } : { item };
}

export function equipMoves(before, after) {
  const worn = JSON.stringify(before?.wears || {}) !== JSON.stringify(after?.wears || {});
  return { gone: slotsGone(before?.holds, after?.holds), came: slotsCame(before?.holds, after?.holds), worn };
}

export function figureIn(state, id) {
  return state?.figures?.find((f) => f.id === id) || null;
}

export function groundIn(state, id) {
  return state?.ground?.find((g) => g.id === id) || null;
}

export function leaves(cue) {
  return LEAVING.has(cue);
}
