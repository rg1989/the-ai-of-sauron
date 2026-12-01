// The music does not flicker. The snapshot names the state of play in one word (game/rules/music_mood.py: explore,
// danger, fight, boss); the music follows a higher word at once, but a lower one only after it has held for HOLD
// game events, so a foe stepping in and out of sight does not throw the music back and forth. A game event is a
// shown state with a new version or a new beat (its v or its seq): the same state shown again is none, and no clock
// counts. The end of a fight (a fight word followed by one of no fight) is the event that brings the music down: it
// comes down with it, even when nothing happens after (docs/notes/loose-ends.md, piece 5). Going down it lands on
// the latest word. No word (the menus, a new game) starts again from explore at once.
//
//   HOLD
//   makeMoodHold(hold = HOLD) -> (word, {v, seq}) -> the word the music plays

export const HOLD = 3;

const RANK = { explore: 0, danger: 1, fight: 2, boss: 3 };
const FIGHTING = new Set(["fight", "boss"]);
const EXPLORE = "explore";
const rank = (word) => RANK[word] ?? 0;

export function makeMoodHold(hold = HOLD) {
  const live = { held: EXPLORE, below: 0, stamp: null };
  return (word, state = {}) => {
    const stamp = `${state.v}:${state.seq}`;
    const fresh = stamp !== live.stamp;
    live.stamp = stamp;
    const ended = fresh && FIGHTING.has(live.held) && !FIGHTING.has(word);
    if (!word) {
      Object.assign(live, { held: EXPLORE, below: 0 });
    } else if (rank(word) >= rank(live.held) || ended) {
      Object.assign(live, { held: word, below: 0 });
    } else if (fresh && ++live.below >= hold) {
      Object.assign(live, { held: word, below: 0 });
    }
    return live.held;
  };
}
