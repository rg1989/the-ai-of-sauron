// The table's pause, wired to the page (docs/SPEC.md 5b, Pause): play/pause.js on the page's play clock, the paused
// mark over the board (ui/paused.js), and this screen's game menu and settings panel. The screen pauses while,
// in play, its game menu or the settings opened from it are open; the host's resume for everyone closes them. The
// host's screen also pauses while it shows a menu screen over a game in play (Leave game took it to the title): no
// voice and no beat plays to a screen that is not in the game, and Continue lets the game go on where it stood.
//
//   makePagePause({post, me, isHost(), root, clock?}) -> {attach({view(), gameMenu, settings}), changed(),
//                                                          take(state), whenSent()}
//     attach: the page's view (ui/page-menus.js), its game menu and its settings panel, once they are made
//     changed(): the game menu or the settings opened or closed, or the page's view changed

import { playClock } from "./clock.js";
import { makePause } from "./pause.js";
import { makePausedView } from "../ui/paused.js";
import { MENU_VIEWS } from "../ui/views.js";

export function makePagePause({ post, me, isHost, root, clock = playClock }) {
  let parts = null;
  const view = makePausedView({ root, onResume: () => pause.resumeAll() });
  const pause = makePause({
    clock,
    post,
    me,
    isHost,
    onView: view.render,
    closeMenus() {
      if (!parts) return;
      parts.gameMenu.close();
      if (parts.settings.isOpen()) parts.settings.close();
    },
  });

  function changed() {
    if (!parts) return;
    const open = parts.gameMenu.isOpen() || parts.settings.isOpen();
    const away = Boolean(isHost()) && MENU_VIEWS.has(parts.view()); // the host left for the title: the game waits
    pause.menus((parts.view() === "play" && open) || away);
  }

  return {
    attach(given) {
      parts = given;
      changed();
    },
    changed,
    take(state) {
      pause.take(state);
      changed();
    },
    whenSent: pause.whenSent,
  };
}
