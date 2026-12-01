// The hero windows (docs/heroes.md section 6): the character sheet (C, or a click on a party card), the inventory
// (I) and a caster's spellbook (K, docs/action-panel.md section 5.3), one window over the board with the hero's
// portrait, name and class at the top and buttons to the other views. Everybody may open any hero's; only the screen that plays the hero's seat (its player, or the host
// covering it) gets the menu and the drag, and a line says who else may change it. It renders the newest snapshot
// whenever what it shows changed. A gear change is POST /api/gear {seat, do, item, slot}; a refusal shows as a
// toast at the pointer and in the window's own line. The sheet's rest (sheet-rest.js) asks rest, hit_die and
// prepare; its head's "Level up" (while picks wait) opens the level-up card's picks (levelup.js). Its keys:
// hero-keys.js (Esc, C, I, K). The spellbook (spellbook-view.js) casts through two hooks: onChoose(heroId, item)
// hands a chosen entry to the action panel, onUse(seat, item) casts one aimed at the hero itself. A hero with no
// spellcasting has no spellbook: its button is not there and opening it says "<Name> casts no spells." as a toast.
//
//   makeHeroWindows({root, latest(), meId(), post, toast, portraitOf, canOpen(), heroForKeys(), levelUp?, target?,
//                    onChoose?(heroId, item) -> chosen?, onUse?(seat, item), held?(), onOpen?()})
//     -> {open(heroId, view), close(), isOpen(), render(state), showing() -> {hero, view} | null}
//     view: "sheet" | "inventory" | "spellbook"; onOpen: told whenever a window opens (the right click's menu closes);
//     held: the panel's chosen entry {hero, id} | null, rung gold in the book

import { clear } from "../dom.js";
import { makeCards } from "./cards.js";
import { makeItemMenu } from "./item-menu.js";
import { makeGearWiring } from "./gear-wiring.js";
import { gearBody } from "./gear.js";
import { heroFigure, heroSeat } from "./who.js";
import { renderSheet } from "./sheet.js";
import { renderInventory } from "./inventory.js";
import { makeFrame, paintHead, wireFrame } from "./hero-frame.js";
import { wireHeroKeys } from "./hero-keys.js";
import { renderSpellbook } from "./spellbook-view.js";
import { hasBook } from "./spellbook.js";

const VIEWS = { sheet: "sheet", inventory: "inventory", spellbook: "spellbook" };
const NONE = () => {};

// Any other command of the hero (rest, hit_die, prepare, a cast outside a fight): POST /api/<route> {seat, ...body};
// a refusal in the line and as a toast, in the server's words. Resolves true when the server took it.
function makeAsker({ post, toast, line, seat }) {
  return async function ask(route, body = {}) {
    if (seat() === null) return false;
    line.textContent = "";
    const answer = await post(route, { seat: seat(), ...body });
    if (answer.ok) return true;
    line.textContent = answer.error || "";
    toast(answer.error);
    return false;
  };
}

// A gear change: POST /api/gear for the seat this screen plays the hero with; a refusal in the line and at the
// pointer.
function makeSender({ post, toast, line, seat }) {
  return async function send(intent, at) {
    if (seat() === null) return;
    line.textContent = "";
    const answer = await post("gear", gearBody(seat(), intent));
    if (answer.ok) return;
    line.textContent = answer.error || "";
    toast(answer.error, { at });
  };
}

// The spellbook's casts (spellbook-view.js): a chosen entry goes to the panel (main.js closes the window), one
// aimed at the hero itself is cast with the seat this screen plays it with.
function bookHooks(book, hero, seat) {
  return {
    meId: book.meId(),
    chosenId: chosenIn(book, hero),
    onChoose: (item) => book.onChoose(hero, item),
    onUse: (item) => seat !== null && book.onUse(seat, item),
  };
}

// The id of the hero's spell the panel has chosen, or null.
function chosenIn(book, hero) {
  const held = book.held();
  return held && held.hero === hero ? held.id : null;
}

// What the window shows; a new key repaints it. The book also follows the fight (whose turn, what is spent) and the
// chosen spell.
function keyOf(shown, seat, figure, state, book) {
  const inBook = shown.view === "spellbook";
  const casts = inBook ? [figure.attacks, state.fight, chosenIn(book, shown.hero)] : Boolean(state.fight);
  return JSON.stringify([shown, seat, figure.name, figure.sheet, state.rest, casts]);
}

// The head and the body of the window for the hero and view shown, the body's scroll kept.
function paintBody(parts, options) {
  const { state, figure, shown, seat, portraitOf, cards, menu, send, ask, open, close, book } = options;
  const { hero, view } = shown;
  const controls = seat !== null;
  const portrait = portraitOf(hero, state);
  paintHead(parts, { state, figure, hero, view, controls, portrait });
  const slotNames = Object.fromEntries(figure.sheet.gear.slots.map((s) => [s.slot, s.name]));
  const wiring = makeGearWiring({ controls, cards, menu, slotNames, send });
  const context = {
    wiring,
    cards,
    portrait,
    state,
    controls,
    ask,
    close,
    openInventory: () => open(hero, "inventory"),
    openBook: hasBook(figure) ? () => open(hero, "spellbook") : null,
    ...bookHooks(book, hero, seat),
  };
  const scroll = parts.body.scrollTop || 0;
  clear(parts.body);
  if (view === "sheet") renderSheet(parts.body, figure, context);
  else if (view === "spellbook") renderSpellbook(parts.body, figure, context);
  else renderInventory(parts.body, figure, context);
  parts.body.scrollTop = scroll;
}

export function makeHeroWindows(options) {
  const { root, latest, meId, post, toast, portraitOf, canOpen, heroForKeys, target = globalThis } = options;
  const levelUp = options.levelUp || { openPicks: () => {} };
  const { onChoose = NONE, onUse = NONE, onOpen = NONE, held = () => null } = options;
  const parts = makeFrame(root);
  const cards = makeCards(parts.card);
  const menu = makeItemMenu(parts.menu, (choice, at) => send(choice, at));
  let shown = null; // {hero, view}
  let shownKey = null;
  let seat = null;
  root.hidden = true;

  const send = makeSender({ post, toast, line: parts.msg, seat: () => seat });
  const ask = makeAsker({ post, toast, line: parts.msg, seat: () => seat });

  const book = { onChoose, onUse, meId, held };
  const fixed = { portraitOf, cards, menu, send, ask, open, close, book };
  const paint = (state, figure) => paintBody(parts, { ...fixed, state, figure, shown, seat });

  function render(state = latest()) {
    if (!shown) return;
    if (!state || state.phase !== "play") return close();
    const figure = heroFigure(state, shown.hero);
    if (!figure) return close();
    seat = heroSeat(state, shown.hero, meId());
    const key = keyOf(shown, seat, figure, state, book);
    if (key === shownKey) return;
    shownKey = key;
    cards.hide();
    menu.close();
    paint(state, figure);
  }

  function open(heroId, view = "sheet") {
    const figure = heroId ? heroFigure(latest(), heroId) : null;
    if (!figure) return;
    if (view === "spellbook" && !hasBook(figure)) return toast(`${figure.name} casts no spells.`);
    const again = shown && shown.hero === heroId;
    if (!again) parts.msg.textContent = "";
    if (!again) parts.body.scrollTop = 0;
    shown = { hero: heroId, view: VIEWS[view] || "sheet" };
    shownKey = null;
    root.hidden = false;
    onOpen();
    render();
  }

  function close() {
    shown = null;
    shownKey = null;
    cards.hide();
    menu.close();
    root.hidden = true;
  }

  const onLevelUp = () => shown && levelUp.openPicks(shown.hero);
  wireFrame(root, parts, {
    view: (view) => shown && open(shown.hero, view),
    close,
    menu,
    levelUp: onLevelUp,
  });
  const showing = () => (shown ? { ...shown } : null);
  wireHeroKeys({ target, showing, open, close, menu, canOpen, heroForKeys });

  return { open, close, render, isOpen: () => Boolean(shown), showing };
}
