// A mature act's bonds in words, for the hover label of a person (docs/notes/mature.md, point 5), from the
// snapshot's mature block: "warm toward Roman, Nina's lover". Empty for anyone with no bond, and in an act with no
// rating.
//
//   bondWords(state, figureId) -> string

const WORDS = {
  warm: (hero) => `warm toward ${hero}`,
  close: (hero) => `close to ${hero}`,
  lover: (hero) => `${hero}'s lover`,
};

function heroName(state, id) {
  const figure = (state.figures || []).find((f) => f.id === id);
  return figure ? figure.name : id;
}

export function bondWords(state, figureId) {
  const bonds = state && state.mature && state.mature.bonds && state.mature.bonds[figureId];
  if (!bonds) return "";
  return Object.entries(bonds)
    .filter(([, bond]) => WORDS[bond])
    .map(([hero, bond]) => WORDS[bond](heroName(state, hero)))
    .join(", ");
}
