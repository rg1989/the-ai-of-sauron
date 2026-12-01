// The rows of the right click's menu, pure (docs/action-panel.md section 5.2): what my hero can do with the thing
// under the pointer, built from the snapshot. A row only says what it would send (the same command a click sends,
// or the hero's own words to the DM for Examine; Steal is the server's rule: POST /api/steal); the page never decides
// whether it is allowed: the server answers, and a refusal shows as a toast. A row is dim, with its reason, when the
// snapshot already says it cannot be done now: the entry is spent ("Action used", "None left"), a chosen cone cannot
// reach, it is another's turn ("Gorp's turn"), the floor is closed (Examine, Steal), a fight is on (Steal). On a figure the hero's entries are grouped (Attacks,
// Spells, Features: ui/menu-groups.js), so the menu stays short. Tiles and the spellbook: ui/menu-tile-rows.js.
//
//   menuOf(target, {state, meId, view, exits}) -> {head, rows} | null     null: nothing to offer (or it is gone)
//     target  {kind: "figure" | "hero", id} | {kind: "item", id, name} | {kind: "door" | "exit" | "object", name,
//             hint, cell} | {kind: "ground", cell, walkable} (the board's hover: ui/board-view.js hoverAt; "hero":
//             the panel's portrait or a party card)
//     view    ui/panel-view.js panelView (null for a screen that plays no seat); exits: the zone's ways out
//     rows    [{label, icon, tint?, do, dim?, why?}], or a group {label, icon, rows, dim?, why?} whose rows open
//             beside it; icon: a glyph of web/icons/gi/; do, one of:
//             {post: route, body, ask?}   POST /api/<route>, after the question `ask` when there is one
//             {say: text}                 the hero's words to the DM, as if typed (Examine)
//             {talk: "Maple, "}           the words to somebody start in the text box
//             {open: {hero, view}}        a hero window
//             {use: {seat, attack}}       an entry aimed at the hero itself
//   entryRow(item, do, {wait, why, plain}) -> row   a row for an entry of ui/attacks.js (shared with the tiles'
//     rows); plain: its title alone (in a group, the level stands in the head above it)
//   WINDOW_ROWS                           the three hero windows as rows: sheet(hero, label?), inventory, spellbook

import { aimOf } from "./attacks.js";
import { outOfReach } from "./area-preview.js";
import { clickIntent } from "./clicks.js";
import { iconOf } from "./icons.js";
import { MENU_ICONS } from "./icon-names.js";
import { entryGroups } from "./menu-groups.js";
import { heroSeat } from "./heroes/who.js";

const PARTY = ["hero", "friend"];
const OUT_OF_REACH = "Out of reach";

function figureOf(state, id) {
  return (state.figures || []).find((f) => f.id === id) || null;
}

function dimmed(row, why) {
  return why ? { ...row, dim: true, why } : row;
}

function labelOf(item) {
  return item.group === "spell" ? `${item.title} · level ${item.level || 1}` : item.title;
}

export function entryRow(item, action, { wait = "", why = "", plain = false } = {}) {
  const icon = iconOf(item);
  const row = { label: plain ? item.title : labelOf(item), icon: icon.name, tint: icon.tint, do: action };
  return dimmed(row, wait || why || (item.spent ? item.why : ""));
}

export const WINDOW_ROWS = {
  sheet: (hero, label = "Character sheet") => ({
    label,
    icon: MENU_ICONS.sheet,
    do: { open: { hero, view: "sheet" } },
  }),
  inventory: (hero, label = "Inventory") => ({
    label,
    icon: MENU_ICONS.inventory,
    do: { open: { hero, view: "inventory" } },
  }),
  spellbook: (hero, label = "Spellbook") => ({
    label,
    icon: MENU_ICONS.spellbook,
    do: { open: { hero, view: "spellbook" } },
  }),
};

// Who acts: my seat and hero, its entries, and whose turn it is when it is not mine ("" when I may act).
function actorOf(view) {
  const wait = view.mode === "wait" ? view.title || "Not your turn" : "";
  const items = view.attacks || [];
  return {
    seat: view.seat,
    hero: view.current,
    items,
    slots: view.slots || [],
    wait,
    turn: view.mode === "turn",
  };
}

function attackOn(actor, target, item) {
  return { post: "attack", body: { seat: actor.seat, target, attack: item.id } };
}

// An entry used on a figure: the same command as its tile chosen and the figure clicked (the lowest slot).
function rowOn(actor, figure, item, plain = false) {
  const why = outOfReach(item, figure.id) ? OUT_OF_REACH : "";
  return entryRow(item, attackOn(actor, figure.id, item), { wait: actor.wait, why, plain });
}

function entriesFor(actor, figure, wanted) {
  return actor.items.filter(wanted).map((item) => rowOn(actor, figure, item));
}

// The entries that may be used on the figure, in their groups (Attacks, Spells, Features: ui/menu-groups.js).
function groupsFor(actor, figure, wanted) {
  const make = (item, { plain }) => rowOn(actor, figure, item, plain);
  return entryGroups(actor.items.filter(wanted), make, actor.slots);
}

// The default blow: the weapon in the hand; spent once the action is.
function attackRow(actor, figure, view) {
  const used = actor.turn && view.economy && view.economy.action === "used";
  const row = {
    label: "Attack",
    icon: MENU_ICONS.attack,
    do: { post: "attack", body: { seat: actor.seat, target: figure.id } },
  };
  return dimmed(row, actor.wait || (used ? "Action used" : ""));
}

function floorClosed(ctx) {
  const floor = ctx.state.floor || { open: true };
  return floor.open ? "" : floor.why || "Wait a moment.";
}

// The hero's words to the DM: dim while the floor is closed, and in a fight when it is not my turn.
function wordsRow(label, icon, text, ctx, actor) {
  return dimmed({ label, icon, do: { say: text } }, floorClosed(ctx) || actor.wait);
}

// Steal is a rule of the server (game/table/stage_steal.py): only outside a fight, the floor open.
function stealRow(figure, ctx, actor) {
  const steal = { post: "steal", body: { seat: actor.seat, target: figure.id } };
  const why = ctx.state.fight ? "Not in a fight." : floorClosed(ctx) || actor.wait;
  return dimmed({ label: "Steal", icon: MENU_ICONS.steal, do: steal }, why);
}

function examineRow(name, ctx, actor) {
  return wordsRow("Examine", MENU_ICONS.examine, `I take a close look at ${name}.`, ctx, actor);
}

const isHostile = (item) => item.group !== "common" && aimOf(item) === "foe";
const isFriendly = (item) => item.group !== "common" && aimOf(item) === "friend";
const isSelf = (item) => item.group !== "common" && aimOf(item) === "self" && !item.spent;
const isMove = (id) => (item) => item.group === "common" && item.id === id;

function foeRows(figure, ctx, actor) {
  return [
    attackRow(actor, figure, ctx.view),
    ...groupsFor(actor, figure, isHostile),
    ...entriesFor(actor, figure, isMove("shove")),
    ...(ctx.state.fight ? entriesFor(actor, figure, isMove("help")) : []),
    stealRow(figure, ctx, actor),
    examineRow(figure.name, ctx, actor),
  ];
}

// Somebody who is no foe and no hero. The server allows a blow only on a foe (game/rules/attack.py), so Attack and
// the weapon attacks are not here; one of the party gets the heals and buffs, anybody else may be shoved.
function personRows(figure, ctx, actor) {
  const ours = PARTY.includes(figure.side);
  const talk = { label: "Talk", icon: MENU_ICONS.talk, do: { talk: `${figure.name}, ` } };
  return [
    ...(ctx.state.fight ? [] : [talk]),
    ...(ours ? groupsFor(actor, figure, isFriendly) : entriesFor(actor, figure, isMove("shove"))),
    stealRow(figure, ctx, actor),
    examineRow(figure.name, ctx, actor),
  ];
}

function windowRows(figure) {
  const rows = [WINDOW_ROWS.sheet(figure.id), WINDOW_ROWS.inventory(figure.id)];
  const caster = Boolean(figure.sheet && figure.sheet.spellcasting);
  return caster ? [...rows, WINDOW_ROWS.spellbook(figure.id)] : rows;
}

const isSelfMove = (item) => item.group === "common" && aimOf(item) === "self" && !item.spent;

// What the acting hero can use on itself, in its groups: the heals and buffs aimed at a friend, and its own entries;
// then the common moves aimed at itself that it may use now (Dash, Dodge, Disengage, Hide in a fight).
function selfRows(figure, actor) {
  const usable = (item) => !item.spent && (isFriendly(item) || isSelf(item));
  const useRow = (item, plain) =>
    entryRow(item, { use: { seat: actor.seat, attack: item.id } }, { wait: actor.wait, plain });
  const make = (item, { plain }) => (isSelf(item) ? useRow(item, plain) : rowOn(actor, figure, item, plain));
  const moves = actor.items.filter(isSelfMove).map((item) => useRow(item, false));
  return [...entryGroups(actor.items.filter(usable), make, actor.slots), ...moves];
}

function heroRows(figure, ctx, actor) {
  if (figure.id === actor.hero) return [...selfRows(figure, actor), ...windowRows(figure)];
  const heals = groupsFor(actor, figure, isFriendly);
  if (heroSeat(ctx.state, figure.id, ctx.meId) !== null) return [...heals, ...windowRows(figure)];
  return [
    ...heals,
    WINDOW_ROWS.sheet(figure.id, "Open character sheet"),
    examineRow(figure.name, ctx, actor),
  ];
}

function figureMenu(target, ctx) {
  const figure = figureOf(ctx.state, target.id);
  if (!figure) return null;
  if (!ctx.view)
    return figure.side === "hero" ? { head: figure.name, rows: [WINDOW_ROWS.sheet(figure.id)] } : null;
  const actor = actorOf(ctx.view);
  if (figure.side === "hero") return { head: figure.name, rows: heroRows(figure, ctx, actor) };
  const rows = figure.side === "foe" ? foeRows(figure, ctx, actor) : personRows(figure, ctx, actor);
  return { head: figure.name, rows };
}

const capital = (text) => text.charAt(0).toUpperCase() + text.slice(1);

// A thing on the ground is named by its item ("pie"): "the pie"; "The Old Well" inside a sentence is "the Old Well".
function theThing(name) {
  if (/^(the|a|an) /i.test(name)) return name.charAt(0).toLowerCase() + name.slice(1);
  return `the ${name}`;
}

// A door, a way out or a set object has its own name: only a leading article is made lower case, none is added
// ("Dorrin Puffcap's diary"), as the board's hint does (board/diorama/hints.js); a way out's "(the mine mouth)" is cut.
function namedThing(name) {
  const bare = name.replace(/ \([^()]*\)$/, "");
  return bare.replace(/^(The|A|An) /, (word) => word.toLowerCase());
}

function itemMenu(target, ctx, actor) {
  const lying = (ctx.state.ground || []).find((g) => g.id === target.id);
  if (!lying) return null;
  const name = target.name || String(lying.item || "thing").replace(/-/g, " ");
  const take = {
    label: "Pick up",
    icon: MENU_ICONS.pickup,
    do: { post: "pick_up", body: { seat: actor.seat, item: target.id } },
  };
  return { head: capital(name), rows: [dimmed(take, actor.wait), examineRow(theThing(name), ctx, actor)] };
}

// The short word for a left click on a door, a way out or a named object, from the board's own hint.
function defaultLabel(target) {
  const hint = target.hint || "";
  if (target.kind === "object") return "Look";
  if (target.kind === "door" && /^Go in/.test(hint)) return "Go in";
  if (target.kind === "door") return /^Try/.test(hint) ? "Try it" : "Open";
  const way = /^Go (up|down|through|over|across|into|out|along|round|under)\b/i.exec(hint);
  return way ? `Go ${way[1].toLowerCase()}` : "Go";
}

const THING_ICONS = { door: MENU_ICONS.door, exit: MENU_ICONS.go, object: MENU_ICONS.look };

// What a left click on that square asks for (ui/clicks.js), as a row's deed.
function clickDeed(cell, ctx, actor) {
  const intent = clickIntent(
    ctx.state,
    actor.seat,
    { cell, figure: null, item: null },
    ctx.exits || [],
    null,
  );
  if (!intent || !intent.route) return null;
  const deed = { post: intent.route, body: intent.body };
  return intent.ask ? { ...deed, ask: intent.ask } : deed;
}

// A door or a way out: its default action, then Examine. A set object's default row is Look: Examine would be a
// second row for the same thing, so it is there only when there is no Look (the critic, on the lectern).
function thingMenu(target, ctx, actor) {
  const deed = target.cell ? clickDeed(target.cell, ctx, actor) : null;
  const first = deed
    ? [dimmed({ label: defaultLabel(target), icon: THING_ICONS[target.kind], do: deed }, actor.wait)]
    : [];
  const name = target.name || "it";
  if (target.kind === "object" && first.length) return { head: capital(name), rows: first };
  return { head: capital(name), rows: [...first, examineRow(namedThing(name), ctx, actor)] };
}

function groundMenu(target, ctx, actor) {
  const deed = target.walkable && target.cell ? clickDeed(target.cell, ctx, actor) : null;
  if (!deed) return null;
  return { head: "", rows: [dimmed({ label: "Walk here", icon: MENU_ICONS.walk, do: deed }, actor.wait)] };
}

const BY_KIND = { item: itemMenu, door: thingMenu, exit: thingMenu, object: thingMenu, ground: groundMenu };

export function menuOf(target, ctx) {
  if (!target || !ctx.state) return null;
  if (target.kind === "figure" || target.kind === "hero") return figureMenu(target, ctx);
  const build = BY_KIND[target.kind];
  return build && ctx.view ? build(target, ctx, actorOf(ctx.view)) : null;
}
