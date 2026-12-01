// The keys of the menu screens and the game menu: Up, Down, Enter and Esc (web/js/ui/views.js menuKey says what a
// key does where). One keydown listener in the capture phase of `target` (window), so a key the menus take never
// reaches the board's or the play screen's own keys (web/js/play/controls.js, web/js/board/keys.js): on the title
// and while the game menu is open the game hears no key. An open settings panel or question hears every key itself.
//
//   wireMenuKeys({target, menus, gameMenu, settings, confirmOpen(), drawer: {isOpen(), close()}})

import { menuKey } from "./views.js";

function typingIn(node) {
  if (!node || !node.tagName) return false;
  return ["INPUT", "TEXTAREA", "SELECT"].includes(node.tagName) || Boolean(node.isContentEditable);
}

export function wireMenuKeys({ target, menus, gameMenu, settings, confirmOpen, drawer }) {
  function run(action, menuOpen) {
    if (menuOpen) return gameMenu.act(action);
    if (action === "menu") return gameMenu.open();
    if (action === "drawer") return drawer.close();
    menus.act(action);
  }

  target.addEventListener(
    "keydown",
    (event) => {
      const menuOpen = gameMenu.isOpen();
      const action = menuKey(event.key, {
        view: menus.view(),
        typing: typingIn(event.target),
        menuOpen,
        settingsOpen: settings.isOpen(),
        confirmOpen: confirmOpen(),
        drawerOpen: drawer.isOpen(),
        shift: Boolean(event.shiftKey),
      });
      if (!action) return;
      event.stopImmediatePropagation();
      if (action === "swallow") return;
      event.preventDefault();
      run(action, menuOpen);
    },
    true,
  );
}
