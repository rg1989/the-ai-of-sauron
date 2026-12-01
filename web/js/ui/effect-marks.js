// The marks a figure carries (docs/notes/heroes.md: `effects`, `concentrating` and `inspired` on every figure), in
// words: a short name for a small mark on the party card and the sheet, and a hover text that says whose it is
// ("Bless, from Nina"). The board's hover label reads the same line for any figure, foes too. Pure: no DOM.
//
//   marksOf(figure, state) -> [{key, short, title, kind: "good" | "bad" | "conc"}]
//   marksLine(figure, state) -> "Bless, from Nina · Concentrating on Bless" | ""

// Effects that work against the one who carries them (spell_effects.py: Bane, Hunter's Mark, Guiding Bolt's glow).
const AGAINST = ["bane", "mark", "guided"];

function titled(id) {
  return String(id)
    .split("-")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

function nameOf(state, id) {
  const figure = (state?.figures || []).find((f) => f.id === id);
  return figure ? figure.name : titled(id);
}

function spellName(figure, state, id) {
  for (const other of state?.figures || []) {
    const effect = (other.effects || []).find((e) => e.spell === id && e.by === figure.id);
    if (effect && effect.name) return effect.name;
  }
  const casting = figure.sheet?.spellcasting;
  const all = casting ? [...casting.cantrips, ...casting.prepared, ...casting.known] : [];
  const spell = all.find((one) => one.id === id);
  return spell ? spell.name : titled(id);
}

function effectMark(effect, state) {
  const name = effect.name || titled(effect.spell);
  const kind = AGAINST.includes(effect.kind) ? "bad" : "good";
  return { key: effect.spell, short: name, title: `${name}, from ${nameOf(state, effect.by)}`, kind };
}

export function marksOf(figure, state) {
  if (!figure) return [];
  const marks = (figure.effects || []).map((effect) => effectMark(effect, state));
  if (figure.concentrating) {
    const title = `Concentrating on ${spellName(figure, state, figure.concentrating)}`;
    marks.push({ key: "concentrating", short: "Concentrating", title, kind: "conc" });
  }
  if (figure.inspired) {
    const title = `Bardic Inspiration: a d${figure.inspired} to add to a failed roll`;
    marks.push({ key: "inspired", short: "Inspired", title, kind: "good" });
  }
  return marks;
}

export function marksLine(figure, state) {
  return marksOf(figure, state)
    .map((mark) => mark.title)
    .join(" · ");
}
