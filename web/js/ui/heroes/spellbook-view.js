// The spellbook window (docs/action-panel.md section 5.3), the third view of the hero windows beside the sheet and
// the inventory: the head line (ability, save DC, spell attack, what the hero concentrates on), then every spell as
// the action panel's tile (ui/panel-tiles.js tileNode, its game-icons.net glyph in the school's colour) with its
// name under it, in shelves (spellbook.js says which and what a click does). Hover: the spell's card in the hero
// window's own card, beside the window or above the tile (cards.js: never over the shelf below). A right click
// opens the menu of a spell tile (ui/menu-tile-rows.js; the tile carries its spell's id and the book its hero's). For the hero's own player a click casts: "choose" hands the entry to the panel (onChoose:
// the window closes, the targeting cursor shows), "use" casts a spell aimed at the hero itself at once, "ask"
// opens the sheet's "On whom?" box under the shelf (sheet-cast.js, outside a fight). A dim spell does nothing.
//
//   renderSpellbook(body, figure, {state, meId, cards, controls, ask, close, onChoose(item) -> chosen?, onUse(item),
//                   chosenId})   chosenId: the spell the panel has chosen (a gold ring); a click on it lets go of it

import { make } from "../dom.js";
import { tileNode } from "../panel-tiles.js";
import { pips } from "./parts.js";
import { castingLine } from "./sheet-spells.js";
import { makeCastFor } from "./sheet-cast.js";
import { bookCard, bookView } from "./spellbook.js";

function abilityNamer(sheet) {
  return (id) => {
    const found = sheet.abilities.find((a) => a.id === id);
    return found ? found.name : id;
  };
}

// The tile's entry: the panel's own (its badge and cost mark), else one drawn from the sheet's spell.
function tileItem(entry) {
  const spell = entry.spell;
  const base = entry.item || {
    id: spell.id,
    name: spell.name,
    group: spell.level ? "spell" : "cantrip",
    cost: spell.cost,
    aim: "foe",
    left: null,
  };
  const school = String(base.school || spell.school || "").toLowerCase() || null;
  return { ...base, school, spent: entry.off };
}

function headPart(view, casting, sheet) {
  const lines = [castingLine(casting, abilityNamer(sheet))];
  if (view.head.concentrating) lines.push(make("p", { className: "sh-conc", text: view.head.concentrating }));
  lines.push(make("p", { className: "sb-hint", text: view.hint }));
  return make("div", { className: "sb-head" }, lines);
}

function shelfHead(shelf) {
  return make("h5", {}, [
    make("span", { text: shelf.title }),
    shelf.pips ? pips(shelf.pips.left, shelf.pips.max, "pips slot") : null,
    make("small", { text: shelf.sub }),
  ]);
}

function spellNode(entry, ctx) {
  const tile = tileNode(tileItem(entry), "sb-tile");
  tile.classList.toggle("ro", !entry.act && !entry.off);
  tile.setAttribute("aria-disabled", String(!entry.act));
  const tag = entry.tag ? make("small", { className: "sb-tag", text: entry.tag }) : null;
  const node = make("div", { className: `sb-spell${entry.off ? " off" : ""}` }, [
    tile,
    make("span", { className: "sb-name", text: entry.name }),
    tag,
  ]);
  tile.dataset.spell = entry.id; // the right click's menu reads it (ui/menu-targets.js)
  tile.classList.toggle("chosen", entry.id === ctx.chosenId);
  ctx.cards.wire(tile, bookCard(entry, ctx.sheet), "aside"); // beside the window: the shelves stay readable
  tile.addEventListener("click", (event) => {
    if (event.stopPropagation) event.stopPropagation();
    ctx.act(entry, tile);
  });
  return node;
}

function shelfNode(shelf, ctx) {
  const boxes = [];
  const tiles = shelf.spells.map((entry) => {
    if (entry.act === "ask") boxes.push(ctx.boxOf(entry));
    return spellNode(entry, ctx);
  });
  const empty = tiles.length
    ? null
    : make("p", { className: "sh-none", text: "No spell of this level prepared." });
  return make("section", { className: `sb-shelf sb-${shelf.key}` }, [
    shelfHead(shelf),
    make("div", { className: "sb-tiles" }, tiles),
    empty,
    ...boxes,
  ]);
}

// Chosen for the panel (the window closes), or let go of when it was the chosen one: the book stays, ring gone.
function choose(ctx, entry, tile) {
  const chosen = ctx.onChoose(entry.item) !== false;
  ctx.chosenId = chosen ? entry.id : null;
  tile.classList.toggle("chosen", chosen);
}

// A click's deed, by what spellbook.js says: choose it for the panel, cast it on the hero, or open its box.
function makeActs(ctx, castFor) {
  const casts = new Map();
  ctx.boxOf = (entry) => {
    const cast = castFor(entry.id, entry.name);
    casts.set(entry.id, cast);
    return cast ? cast.panel : null;
  };
  ctx.act = (entry, tile) => {
    ctx.cards.hide();
    if (entry.act === "choose") return choose(ctx, entry, tile);
    if (entry.act === "use") {
      ctx.onUse(entry.item);
      return ctx.close();
    }
    const cast = casts.get(entry.id);
    if (entry.act === "ask" && cast) cast.button.click();
  };
}

export function renderSpellbook(body, figure, context) {
  const { state, meId, cards, controls, ask, close, onChoose, onUse, chosenId = null } = context;
  const view = bookView(state, figure.id, meId);
  if (!view) return;
  const sheet = figure.sheet;
  const ctx = { cards, sheet, close, onChoose, onUse, chosenId };
  makeActs(ctx, makeCastFor(figure, { state, controls, ask, close }));
  const shelves = view.shelves.map((shelf) => shelfNode(shelf, ctx));
  const book = make("div", { className: "sb-book" }, [headPart(view, sheet.spellcasting, sheet), ...shelves]);
  book.dataset.hero = figure.id;
  body.append(book);
}
