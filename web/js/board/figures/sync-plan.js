// What a snapshot changes on the board (pure: no three.js and no DOM). The board shows the figures and ground
// items of the party's zone that the party sees: the server sends only those (game/rules/sight.py, the snapshot's
// map.fog). A figure a cue is playing belongs to its cue until the cue is over; a figure that leaves the snapshot
// without a cue still goes (the state is the only truth): out of sight (the snapshot has a fog) it fades out
// quietly, else the board says so in the console. A new zone is a new board: every figure of the old one goes.
//
//   shownFigures(state) -> the snapshot's figures that stand on the board
//   planSync(known, state, lastZone) -> {add, update, busy, gone, unseen, newZone}
//       known: Map id -> {busy}; add, update: snapshot figures; busy, gone, unseen: ids; unseen: they left the
//       party's sight (a quiet fade, never the burst or the flee look; they fade in when the snapshot shows them)
//   planGround(known, state) -> {add, gone}    known: Set of ground item ids on the board
//   downOf(snap) -> true when the figure lies down: the snapshot has no down field (the server tells it as a
//       state event), so it is a figure at 0 HP that is not a creature about to be caught (a creature of the
//       other side bursts at 0 HP: game/rules/catch.py catchable). A `down` field, if one is sent, wins.

const onBoard = (state, thing) => !state.zone || !thing.zone || thing.zone === state.zone;

export function shownFigures(state) {
  return (state?.figures || []).filter((f) => onBoard(state, f) && f.status !== "gone");
}

// The known figures the snapshot no longer shows: a cue's still, one out of the party's sight fades, the rest go.
function planLeaving(plan, known, state, ids) {
  const fogged = !!state?.map?.fog;
  for (const [id, mine] of known) {
    if (ids.has(id)) continue;
    if (plan.newZone) plan.gone.push(id);
    else if (mine.busy) plan.busy.push(id);
    else if (fogged) plan.unseen.push(id);
    else plan.gone.push(id);
  }
}

export function planSync(known, state, lastZone) {
  const newZone = lastZone !== undefined && lastZone !== null && state.zone !== lastZone;
  const plan = { add: [], update: [], busy: [], gone: [], unseen: [], newZone };
  const shown = newZone ? [] : shownFigures(state);
  for (const f of shown) {
    const mine = known.get(f.id);
    if (!mine) plan.add.push(f);
    else if (mine.busy) plan.busy.push(f.id);
    else plan.update.push(f);
  }
  planLeaving(plan, known, state, new Set(shown.map((f) => f.id)));
  if (newZone) plan.add = shownFigures(state);
  return plan;
}

export function planGround(known, state) {
  const here = (state?.ground || []).filter((g) => onBoard(state, g));
  const ids = new Set(here.map((g) => g.id));
  return {
    add: here.filter((g) => !known.has(g.id)),
    gone: [...known].filter((id) => !ids.has(id)),
  };
}

const PARTY = ["hero", "friend"];

export function downOf(snap) {
  if (typeof snap.down === "boolean") return snap.down;
  if (!(snap.hp <= 0) || !(snap.max_hp > 0)) return false;
  const caught = snap.kind !== "person" && !PARTY.includes(snap.side);
  return !caught;
}
