// The two states of a screen, pure. "latest" is the newest snapshot received (from the hello or the newest beat):
// it drives the floor, the turn bar and every control. "shown" is the state of the beat being played: it drives
// the board, the party cards and the zone name.
//
//   makeStates() -> {latest, shown, take(state), show(state), reset(state), onLatest(fn), onShown(fn)}
//     take(state)   a newer (or equal) version becomes latest; returns whether it did
//     show(state)   the board has reached this state
//     reset(state)  a hello: both at once
//     listeners get (state, before)

export function makeStates() {
  const latestFns = [];
  const shownFns = [];
  const states = { latest: null, shown: null };

  function tell(fns, state, before) {
    for (const fn of fns) fn(state, before);
  }

  states.take = (state) => {
    if (!state) return false;
    if (states.latest && state.v < states.latest.v) return false;
    const before = states.latest;
    states.latest = state;
    tell(latestFns, state, before);
    return true;
  };

  states.show = (state) => {
    if (!state) return;
    const before = states.shown;
    states.shown = state;
    tell(shownFns, state, before);
  };

  states.reset = (state) => {
    const before = states.latest;
    states.latest = state;
    tell(latestFns, state, before);
    states.show(state);
  };

  states.onLatest = (fn) => latestFns.push(fn);
  states.onShown = (fn) => shownFns.push(fn);
  return states;
}
