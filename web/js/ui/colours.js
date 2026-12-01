// The colour a speaker's name has in the subtitle and the story log: the narrator gold, a player's own words blue,
// every other figure one of seven colours picked by its id (the same id gets the same colour on every screen).

const PALETTE = ["#e9b872", "#8fc1e3", "#d39bd8", "#9ed6a5", "#f08f7f", "#c7c27a", "#7fd1c7"];

function hash(text) {
  let value = 0;
  for (const char of text) value = (value * 31 + char.charCodeAt(0)) >>> 0;
  return value;
}

export function speakerColour(by, kind) {
  if (kind === "narrator") return "#f2c25a";
  if (kind === "player") return "#9cc3ff";
  return PALETTE[hash(by || "") % PALETTE.length];
}
