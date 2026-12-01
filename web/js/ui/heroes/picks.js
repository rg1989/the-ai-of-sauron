// The generic picker's rules, pure (docs/heroes.md section 2, `pending`): a level-up's picks, each either "choose
// count of the options" (spells, a fighting style, expertise) or "share out points" (the Ability Score
// Improvement: points over the options, each option at most its `most`). The prepared-spell picker is the same
// with `upTo` (choose up to count). The window shows them; the server judges the answer.
//
//   startAnswers(picks) -> {pickId: [optionIds] | {optionId: n}}   empty, or a pick's own `chosen` ids
//   toggle(pick, answer, optionId) -> answer           a count pick: on or off (no more than count are on)
//   shift(pick, answer, optionId, step) -> answer      a points pick: one point on (+1) or off (-1)
//   pickDone(pick, answer) -> bool                     count picks: exactly count (upTo: at most); points: all out
//   allDone(picks, answers) -> bool
//   progress(pick, answer) -> "1 of 2 chosen" | "1 point left" | "All 2 points given"
//   levelBody(seat, picks, answers) -> {seat, picks}   the level command (docs/heroes.md section 3)

function isPoints(pick) {
  return typeof pick.points === "number";
}

function spentPoints(answer) {
  return Object.values(answer || {}).reduce((sum, n) => sum + n, 0);
}

export function startAnswers(picks) {
  const answers = {};
  for (const pick of picks || []) {
    answers[pick.id] = isPoints(pick) ? {} : [...(pick.chosen || [])];
  }
  return answers;
}

export function toggle(pick, answer, optionId) {
  const chosen = answer || [];
  if (chosen.includes(optionId)) return chosen.filter((id) => id !== optionId);
  if (chosen.length >= pick.count) return pick.count === 1 ? [optionId] : chosen;
  return [...chosen, optionId];
}

function mostOf(pick, optionId) {
  const option = pick.options.find((one) => one.id === optionId);
  return option && typeof option.most === "number" ? option.most : pick.points;
}

export function shift(pick, answer, optionId, step) {
  const now = { ...(answer || {}) };
  const has = now[optionId] || 0;
  const next = has + step;
  if (next < 0 || next > mostOf(pick, optionId)) return now;
  if (step > 0 && spentPoints(now) >= pick.points) return now;
  if (next === 0) delete now[optionId];
  else now[optionId] = next;
  return now;
}

export function pickDone(pick, answer) {
  if (isPoints(pick)) return spentPoints(answer) === pick.points;
  const n = (answer || []).length;
  return pick.upTo ? n <= pick.count : n === pick.count;
}

export function allDone(picks, answers) {
  return (picks || []).every((pick) => pickDone(pick, answers[pick.id]));
}

export function progress(pick, answer) {
  if (isPoints(pick)) {
    const left = pick.points - spentPoints(answer);
    if (!left) return `All ${pick.points} ${pick.points === 1 ? "point" : "points"} given`;
    return `${left} ${left === 1 ? "point" : "points"} left`;
  }
  return `${(answer || []).length} of ${pick.count} chosen`;
}

export function levelBody(seat, picks, answers) {
  const out = {};
  for (const pick of picks || []) {
    out[pick.id] = isPoints(pick) ? { ...(answers[pick.id] || {}) } : [...(answers[pick.id] || [])];
  }
  return { seat, picks: out };
}

// An option's text without the server's "(not in play yet)", and whether it said so.
//   optionWords(option) -> {text, later}
const LATER = /\s*\(not in play yet\)\s*$/;

export function optionWords(option) {
  const text = option.text || "";
  return { text: text.replace(LATER, ""), later: LATER.test(text) };
}
