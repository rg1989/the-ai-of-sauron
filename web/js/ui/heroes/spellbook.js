// What the spellbook shows (docs/action-panel.md section 5.3), pure: every spell of a caster in shelves (Cantrips;
// Level 1, Level 2 ... with their slots; Not prepared, with when that may change) and, for each, what a click does
// now. Only the screen that plays the hero's seat casts (who.js heroSeat); anyone else's book is read only. A spell
// the board does not run (play false, or no panel entry in the snapshot), or one not prepared, is dim with its
// reason for everybody. For the hero's own player: in a fight on another's turn every spell waits ("Gorp's
// turn"); otherwise the panel's own entry (ui/attacks.js, spent by the fight on the hero's turn) says whether it
// is spent and why. A spell aimed at the hero itself is cast at once in a fight; outside a fight a heal or a buff
// keeps the sheet's "On whom?" box (cast.js castables); any other is chosen, exactly as its panel tile is. The numbers are the server's, never worked out here.
//
//   hasBook(figure) -> bool                         a hero with sheet.spellcasting
//   bookView(state, heroId, meId) -> null | {name, head, readOnly, hint, shelves}
//     head     {ability, dc, attack, concentrating: "Concentrating on Bless" | ""}
//     readOnly "" for the hero's own player, else "Only Sam casts Nina's spells." (a player named like the hero,
//              or with no name: "Only its own player casts Roman's spells.")
//     hint     the line under the head: readOnly, else how to cast, else that nothing can be cast now
//     shelves  [{key: "cantrips" | "level-<n>" | "unprepared", title, sub, pips: {left, max} | null, spells}]
//     spells   [{id, name, level, spell, item | null, tags, tag, off, why, act: "choose" | "use" | "ask" | null}]
//              tag: the words under the tile ("not in play yet" | "not prepared" | "")
//              item: the panel's entry (null when the snapshot has none); off: dim; why: the reason it is
//   bookCard(spell, sheet) -> {title, sub, lines, note}   the sheet's spellCard, the entry's numbers before the
//                                                         spell's words, and the hint or the reason as its note

import { attackItems } from "../attacks.js";
import { tipOf } from "../panel-tip.js";
import { currentOf } from "../turns.js";
import { castables } from "./cast.js";
import { spellCard } from "./sheet-spells.js";
import { changesWords, concentratingLine, spellTags } from "./spell-words.js";
import { heroFigure, heroSeat } from "./who.js";

const LATER = "Not in play yet";
const NUMBERS = new Set(["roll", "save", "damage", "math", "area", "left"]);
const HINTS = {
  choose: {
    foe: "Click to choose it, then click a foe.",
    friend: "Click to choose it, then click a friend.",
  },
  use: "Click to cast it.",
  ask: { self: "Click to cast it.", friend: "Click to cast it, then choose on whom." },
};

export function hasBook(figure) {
  return Boolean(figure && figure.sheet && figure.sheet.spellcasting);
}

function nameOf(state, id) {
  const figure = (state.figures || []).find((f) => f.id === id);
  return figure ? figure.name : id;
}

// Who casts from this book, for anyone else's screen; a player named like the hero is "its own player" (the line
// read "Only Roman casts Roman's spells.").
function ownerOf(state, heroId, heroName) {
  const seat = (state.seats || []).find((s) => s.hero === heroId);
  const owner = seat && seat.owner_name ? seat.owner_name : "";
  return owner && owner !== heroName ? owner : "its own player";
}

// Who acts now: {mine, waiting: "Gorp's turn" | "", fight: the fight when it is the hero's turn, else null}.
function turnOf(state, heroId) {
  const fight = state.fight;
  if (!fight) return { waiting: "", fight: null };
  const current = currentOf(fight);
  if (current === heroId) return { waiting: "", fight };
  return { waiting: `${nameOf(state, current)}'s turn`, fight: null };
}

function plural(n, word) {
  return `${n} ${word}${n === 1 ? "" : "s"}`;
}

function levelShelf(level, slots, spells) {
  const slot = slots.find((s) => s.level === level);
  return {
    key: `level-${level}`,
    title: `Level ${level}`,
    sub: slot ? `${slot.left} of ${plural(slot.max, "slot")}` : "no slot of this level",
    pips: slot ? { left: slot.left, max: slot.max } : null,
    spells,
  };
}

function shelvesOf(casting) {
  const levels = new Set([...casting.slots.map((s) => s.level), ...casting.prepared.map((s) => s.level)]);
  const ordered = [...levels].sort((a, b) => a - b);
  const shelves = [
    { key: "cantrips", title: "Cantrips", sub: "at will", pips: null, spells: casting.cantrips },
  ];
  for (const level of ordered) {
    const spells = casting.prepared.filter((s) => s.level === level);
    shelves.push(levelShelf(level, casting.slots, spells));
  }
  const later = [...(casting.known || [])].sort((a, b) => a.level - b.level);
  if (later.length) {
    const sub = changesWords(casting.changes);
    shelves.push({ key: "unprepared", title: "Not prepared", sub, pips: null, spells: later, later: true });
  }
  return shelves;
}

// What a click does for the hero's own player, when the spell may be cast now.
function actOf(item, ctx) {
  if (item.aim === "self" && ctx.turn.fight) return "use";
  if (!ctx.state.fight && ctx.asks.has(item.id)) return "ask";
  if (item.aim === "self") return "use";
  return "choose";
}

function reasonOf(spell, item, later, ctx) {
  if (spell.play === false || (!later && !item)) return LATER;
  if (later) return "Not prepared";
  if (!ctx.controls) return "";
  if (ctx.turn.waiting) return ctx.turn.waiting;
  return item.spent ? item.why : "";
}

// The sheet's tags; a spell the board does not run, or one not prepared, says so first.
function tagsOf(spell, why, later, sheet) {
  if (why === LATER) return ["not in play yet"];
  return later ? ["not prepared"] : spellTags(spell, sheet);
}

// The words under a tile: only why the spell is out of reach for good (the rest is in its card).
function tagOf(why, later) {
  if (why === LATER) return "not in play yet";
  return later ? "not prepared" : "";
}

function bookSpell(spell, later, ctx) {
  const item = later ? null : ctx.items.get(spell.id) || null;
  const why = reasonOf(spell, item, later, ctx);
  const tags = tagsOf(spell, why, later, ctx.sheet);
  const act = ctx.controls && !why ? actOf(item, ctx) : null;
  const card = { why, act, aim: item ? item.aim : null, later, readOnly: ctx.readOnly, changes: ctx.changes };
  return {
    id: spell.id,
    name: spell.name,
    level: spell.level,
    spell,
    item,
    tags,
    tag: tagOf(why, later),
    off: Boolean(why),
    why,
    act,
    card,
  };
}

export function bookView(state, heroId, meId) {
  const figure = heroFigure(state, heroId);
  if (!hasBook(figure)) return null;
  const casting = figure.sheet.spellcasting;
  const controls = heroSeat(state, heroId, meId) !== null;
  const turn = turnOf(state, heroId);
  const readOnly = controls
    ? ""
    : `Only ${ownerOf(state, heroId, figure.name)} casts ${figure.name}'s spells.`;
  const ctx = {
    state,
    controls,
    turn,
    readOnly,
    sheet: figure.sheet,
    changes: changesWords(casting.changes),
    items: new Map(attackItems(figure, turn.fight).map((item) => [item.id, item])),
    asks: castables(figure, state),
  };
  const shelves = shelvesOf(casting).map(({ later, ...shelf }) => ({
    ...shelf,
    spells: shelf.spells.map((spell) => bookSpell(spell, Boolean(later), ctx)),
  }));
  const head = { ability: casting.ability, dc: casting.dc, attack: casting.attack };
  const hint = readOnly || hintOf(shelves);
  return {
    name: figure.name,
    head: { ...head, concentrating: concentratingLine(casting) },
    readOnly,
    hint,
    shelves,
  };
}

function hintOf(shelves) {
  const any = shelves.some((shelf) => shelf.spells.some((spell) => spell.act));
  return any
    ? "Click a spell to cast it. Hover one for what it does."
    : "Nothing to cast now: hover a spell for why.";
}

function noteOf({ why, act, aim, later, readOnly, changes }) {
  if (later && why === "Not prepared" && changes) return `${why}: ${changes}.`;
  if (why) return `${why}.`;
  if (readOnly) return readOnly;
  const hint = HINTS[act];
  if (!hint) return "";
  return typeof hint === "string" ? hint : hint[aim] || hint.foe || hint.self;
}

export function bookCard(entry, sheet) {
  const base = spellCard(entry.spell, sheet);
  const words = entry.spell.text ? base.lines.slice(-1) : [];
  const head = entry.spell.text ? base.lines.slice(0, -1) : base.lines;
  const numbers = entry.item ? tipOf(entry.item).lines.filter((line) => NUMBERS.has(line.key)) : [];
  return {
    title: base.title,
    sub: base.sub,
    lines: [...head, ...numbers.map((line) => line.text), ...words],
    note: noteOf(entry.card),
  };
}
