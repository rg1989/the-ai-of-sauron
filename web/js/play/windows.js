// The hero windows and the right click's menu, wired to the page (docs/heroes.md section 6, docs/action-panel.md
// sections 5.1 to 5.3). The right click and its Esc are wired first (play/right-click.js), so that Esc closes the
// open menu, or lets go of the chosen entry, before the hero windows' Esc (ui/heroes/hero-keys.js) and the game
// menu's (ui/menu-keys.js: made after this). Then the character sheet (C, a party card), the inventory (I) and
// the spellbook (K): the book's casts are the panel's own (ui/heroes/book-hooks.js). A row of the menu sends what
// a click would (ui/menu-run.js); its rows are built from the newest snapshot (ui/menu-rows.js for the board, the
// portrait and the party cards; ui/menu-tile-rows.js for a tile and a spell in the book).
//
//   wireWindows({states, me, composer, choice, post, levelUp, boardView, chosenAttack(), controls(), repaint()})
//     -> {heroes, rightClick: {board({found, x, y}), refresh(), close()}, letGo()}
//     controls(): play/controls.js, made later; repaint(): the panel and the pointer after the choice changed;
//     letGo(): the chosen entry is let go of (a right click, Esc, a use)

import { byId } from "../ui/dom.js";
import { toast } from "../ui/toast.js";
import { confirmAt } from "../ui/confirm.js";
import { portraitOf } from "../ui/seats.js";
import { panelView } from "../ui/panel-view.js";
import { makeContextMenu } from "../ui/context-menu.js";
import { menuOf } from "../ui/menu-rows.js";
import { tileMenuOf } from "../ui/menu-tile-rows.js";
import { makeMenuRun } from "../ui/menu-run.js";
import { makeHeroWindows } from "../ui/heroes/hero-window.js";
import { wirePartyClicks } from "../ui/heroes/party-click.js";
import { openerHero } from "../ui/heroes/who.js";
import { makeBookHooks } from "../ui/heroes/book-hooks.js";
import { wireRightClick } from "./right-click.js";

const TILE_KINDS = new Set(["tile", "sneak", "spell"]);
const OVERLAYS = ["gamemenu", "settings", "confirm"];

const overlayOpen = () => OVERLAYS.some((id) => !byId(id).hidden);
const onPlayScreen = () => document.body.dataset.view === "play";

// The spell's tile in the open spellbook of that hero, or null.
function bookTile(hero, id) {
  const book = document.querySelector(`.sb-book[data-hero="${hero}"]`);
  return book ? book.querySelector(`.tile[data-spell="${id}"]`) : null;
}

// What a row of the menu does (ui/menu-run.js), on the page's own parts; the windows and the controls come later.
function menuRun({ composer, choice, post, controls, repaint }, heroes) {
  return makeMenuRun({
    post,
    toast,
    confirm: confirmAt,
    say: (text) => composer.say(text),
    startWords: (text) => composer.startWords(text),
    open: (hero, window) => heroes().open(hero, window),
    use: (seat, item) => controls().onUse(seat, item),
    sneak: (seat, on) => controls().onSneak(seat, on),
    choice,
    closeWindow: () => heroes().close(),
    repaint,
    bookTile,
  });
}

function heroWindows({ states, me, composer, choice, post, levelUp, controls, repaint }, heroes, onOpen) {
  const bookHooks = makeBookHooks({
    choice,
    latest: () => states.latest,
    picker: byId("heroPick"),
    repaint,
    close: () => heroes().close(),
    use: (seat, item) => controls().onUse(seat, item),
  });
  return makeHeroWindows({
    root: byId("heroWindow"),
    latest: () => states.latest,
    meId: () => me.id,
    post,
    toast,
    portraitOf,
    canOpen: () => onPlayScreen() && !overlayOpen(),
    heroForKeys: () => openerHero(states.latest, me.id, composer.seat()),
    levelUp,
    ...bookHooks,
    onOpen,
  });
}

export function wireWindows(deps) {
  const { states, me, composer, choice, boardView, chosenAttack, repaint } = deps;
  let heroes = null;
  const view = () =>
    panelView({ latest: states.latest, shown: states.shown, meId: me.id, seat: composer.seat() });

  function letGo() {
    choice.letGo();
    repaint();
  }

  function build(target) {
    const ctx = { state: states.latest, meId: me.id, view: view(), exits: boardView.exits() };
    return TILE_KINDS.has(target.kind) ? tileMenuOf(target, ctx) : menuOf(target, ctx);
  }

  const rightClick = wireRightClick({
    doc: document,
    target: globalThis,
    canvas: byId("board"),
    menu: makeContextMenu(byId("contextMenu"), { run: menuRun(deps, () => heroes) }),
    build,
    chosen: chosenAttack,
    letGo,
    panelHero: () => view()?.hero.id ?? null,
    blocked: () => heroes.isOpen() || overlayOpen() || !byId("levelUp").hidden, // their own Esc
    active: onPlayScreen,
    zone: () => states.latest && states.latest.zone,
  });
  heroes = heroWindows(
    deps,
    () => heroes,
    () => rightClick.close(),
  );
  wirePartyClicks(byId("party"), (hero) => heroes.open(hero, "sheet"));
  return { heroes, rightClick, letGo };
}
