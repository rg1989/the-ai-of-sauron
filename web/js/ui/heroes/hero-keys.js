// The keys of the hero windows (hero-window.js): one keydown listener on the window, in the capture phase (made
// before the menu keys, ui/menu-keys.js). While a window is open it hears every key first: Esc closes the item menu
// or the window, C, I and K (core/keymap.js "sheet", "inventory", "spellbook") switch to that view or close it when
// it shows, and no other key reaches the game behind. When none is open, C, I and K open the hero of heroForKeys()
// (not while typing, and only when canOpen()); K for a hero who casts no spells says so (hero-window.js).
//
//   wireHeroKeys({target, showing(), open(hero, view), close(), menu: {isOpen(), close()}, canOpen(),
//                 heroForKeys()})

import { actionOf } from "../../core/keymap.js";

const VIEWS = new Set(["sheet", "inventory", "spellbook"]);

function typingIn(node) {
  if (!node || !node.tagName) return false;
  return ["INPUT", "TEXTAREA", "SELECT"].includes(node.tagName) || Boolean(node.isContentEditable);
}

function swallow(event) {
  if (event.preventDefault) event.preventDefault();
  if (event.stopImmediatePropagation) event.stopImmediatePropagation();
}

function whileOpen(event, { showing, open, close, menu }) {
  const action = actionOf(event);
  if (event.key !== "Escape" && !VIEWS.has(action)) {
    if (event.stopPropagation) event.stopPropagation(); // the game behind hears nothing
    return;
  }
  swallow(event);
  if (event.key === "Escape") return menu.isOpen() ? menu.close() : close();
  if (event.repeat) return;
  const shown = showing();
  if (shown.view === action) close();
  else open(shown.hero, action);
}

export function wireHeroKeys(options) {
  const { target, showing, open, canOpen, heroForKeys } = options;
  target.addEventListener(
    "keydown",
    (event) => {
      if (showing()) return whileOpen(event, options);
      if (typingIn(event.target) || event.repeat || !canOpen()) return;
      const action = actionOf(event);
      if (!VIEWS.has(action)) return;
      swallow(event);
      open(heroForKeys(), action);
    },
    true,
  );
}
