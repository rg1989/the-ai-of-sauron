// The DM's patience on the party cards (docs/notes/patience-design.md section 5), pure: no DOM. The snapshot's seat
// says its player's mood (calm, amused, irritated, angry, fed_up) and how many rolls its hero still makes at a
// disadvantage after a mishap (jinx); every screen reads the same seat. No number of points is ever shown.
//
//   moodMark(mood, who) -> {mood, short, title} | null     null at calm (no mark); who: "you" or the player's name
//   jinxMarks(seat) -> [{key: "jinx", short, title, kind: "bad"}] | []   a mark like a spell's (ui/effect-marks.js)

const MOODS = {
  amused: { short: "amused", title: (who) => `The DM is amused by ${who}` },
  irritated: { short: "irritated", title: (who) => `The DM is irritated with ${who}` },
  angry: {
    short: "angry",
    title: (who) => `The DM is angry with ${who}: one more and the world pushes back`,
  },
  fed_up: {
    short: "fed up",
    title: (who) => `The DM is fed up with ${who}: more fooling around brings mishaps`,
  },
};

export function moodMark(mood, who) {
  const found = MOODS[mood];
  if (!found) return null;
  return { mood, short: found.short, title: found.title(who) };
}

export function jinxMarks(seat) {
  const left = seat && seat.jinx ? seat.jinx : 0;
  if (!left) return [];
  const rolls = left === 1 ? "the next roll" : `the next ${left} rolls`;
  return [
    { key: "jinx", short: "Bad luck", title: `Bad luck: ${rolls} at a disadvantage (a mishap)`, kind: "bad" },
  ];
}
