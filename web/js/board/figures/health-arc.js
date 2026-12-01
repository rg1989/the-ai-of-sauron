// The health arc inside a figure's base ring, pure (play-1 finding 10: a foe's red ring round a green arc read as a
// friend at a glance, a hurt hero's yellow arc as a neutral, and the arc told players the foe's health). Only the
// party shows it (heroes and friends), in one warm white that is no side's colour; a foe or a neutral shows none.
//
//   healthArc(look) -> null | {fraction, colour}    look: {side, hp, max_hp, down}

export const ARC_COLOUR = "#f3e8cf";
const PARTY = ["hero", "friend"];

export function healthArc(look) {
  if (!look || !PARTY.includes(look.side) || look.down) return null;
  const max = Number(look.max_hp);
  if (!(max > 0)) return null;
  const fraction = Math.max(0, Math.min(1, Number(look.hp) / max));
  return fraction > 0 ? { fraction, colour: ARC_COLOUR } : null;
}
