// The right click on the play page, wired (docs/action-panel.md sections 5.1 and 5.2). The browser's own menu never
// opens on any screen of the page (the owner: "at the very least the right-click of the browser should be
// disabled"): one `contextmenu` listener on the document prevents it; only a text box keeps it. On the play screen
// a right click first lets go of a chosen entry; with nothing chosen it opens the game's menu (ui/context-menu.js)
// for what is under the pointer: on the page what the element says
// (ui/menu-targets.js), on the board what the board found (ui/board-view.js onMenu: a right drag still turns the
// camera, only a press that did not move is a click, so the canvas's own `contextmenu` asks for nothing). Esc closes
// the open menu, else lets go of the chosen entry, before the hero windows' and the game menu's Esc (this listener
// is made first, in the capture phase); while a window, the game menu or a question is open, or while typing, Esc
// is theirs. A new snapshot repaints the open menu (a row goes dim) or closes it (the thing is gone, the play screen
// is no longer shown, the party is in another zone). A hero window that opens closes it too (play/windows.js).
//
//   wireRightClick({doc, target, canvas, menu, build(target) -> menu | null, chosen() -> item | null, letGo(),
//                   panelHero() -> hero id | null, blocked() -> bool, active() -> bool, zone() -> id})
//     -> {board({found, x, y}), refresh(), close()}
//     menu: ui/context-menu.js; build: the rows of a target (ui/menu-rows.js, ui/menu-tile-rows.js); chosen, letGo:
//     the panel's chosen entry; blocked: a window, the game menu, the settings or a question is open; active: the
//     play screen shows; zone: the newest state's zone (a menu opened in another zone closes)

import { isInventoryItem, keepsBrowserMenu, targetOf } from "../ui/menu-targets.js";

function typingIn(node) {
  if (!node || !node.tagName) return false;
  return ["INPUT", "TEXTAREA", "SELECT"].includes(node.tagName) || Boolean(node.isContentEditable);
}

function swallow(event) {
  event.preventDefault();
  event.stopImmediatePropagation();
}

export function wireRightClick(deps) {
  const { doc, target = globalThis, canvas, menu, build, chosen, letGo, panelHero } = deps;
  const { blocked = () => false, active = () => true, zone = () => null } = deps;
  let open = null; // what the open menu is for
  let openZone = null; // the zone it was opened in

  function show(what, at) {
    const shown = what ? build(what) : null;
    open = shown ? what : null;
    openZone = zone();
    menu.open(shown, at);
  }

  function close() {
    open = null;
    menu.close();
  }

  // A new snapshot: the menu closes when the play screen is gone or the party is elsewhere, else it is built again.
  function refresh() {
    if (!open || !menu.isOpen()) return;
    if (!active() || zone() !== openZone) return close();
    const again = build(open);
    if (!again) open = null;
    menu.update(again);
  }

  // A right click: it lets go of a chosen entry; with nothing chosen it opens the menu of what is under it.
  function rightClick(what, at) {
    if (chosen()) return letGo();
    show(what, at);
  }

  function onContextMenu(event) {
    if (keepsBrowserMenu(event.target)) return;
    event.preventDefault(); // on every screen of the page (the title, the lobby too)
    if (!active() || event.target === canvas || isInventoryItem(event.target)) return;
    rightClick(targetOf(event.target, { hero: panelHero() }), { x: event.clientX, y: event.clientY });
  }

  function onKey(event) {
    if (event.key !== "Escape") return;
    if (menu.isOpen()) {
      swallow(event);
      return menu.close();
    }
    if (blocked() || typingIn(event.target) || !chosen()) return;
    swallow(event);
    letGo();
  }

  doc.addEventListener("contextmenu", onContextMenu, true);
  target.addEventListener("keydown", onKey, true);

  return {
    board: ({ found, x, y }) => rightClick(found, { x, y }),
    refresh,
    close,
  };
}
