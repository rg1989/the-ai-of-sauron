// The menu screens and the game menu, wired to the page (docs/SPEC.md 5b): the menu screens (ui/menus.js) on
// #menus, the game menu (ui/game-menu.js) on #gamemenu with the corner's and the lobby's menu buttons, and their
// keys (ui/menu-keys.js) on the window. The settings panel is made in main.js and handed in. The tab's "entered"
// mark is kept in sessionStorage; ?enter=1 sets it (a scripted screen goes straight to the lobby or the game). In
// play the game menu and the settings opened from it pause the whole table (play/page-pause.js on #paused). The
// interface sounds (ui/ui-sounds.js, play/sfx.js) are wired here too: the game menu opens and closes with its own.
//
//   makePageMenus({states, me, post, settings, voice, log, refresh()}) -> {view(), latest(state, before),
//                                                                          pauseChanged()}
//     refresh(): render the page again (main.js: the screen's latest and shown)
//     pauseChanged(): the settings panel opened or closed (main.js makes it with onChange)

import { byId } from "./dom.js";
import { confirmAt } from "./confirm.js";
import { toast } from "./toast.js";
import { isHost } from "./seats.js";
import { makeMenus } from "./menus.js";
import { makeGameMenu } from "./game-menu.js";
import { wireMenuKeys } from "./menu-keys.js";
import { makePagePause } from "../play/page-pause.js";
import { enteredFromUrl, makeEntered } from "./views.js";
import { wireUiSounds } from "./ui-sounds.js";
import { pageSfx } from "../play/sfx.js";

function tabStore() {
  try {
    return sessionStorage;
  } catch {
    return null;
  }
}

function menuNodes() {
  const ids = {
    root: "menus",
    title: "titleScreen",
    titleMenu: "titleMenu",
    stories: "storiesScreen",
    storiesBack: "storiesBack",
    storiesKicker: "storiesKicker",
    storyCards: "storyCards",
    saves: "savesScreen",
    savesBack: "savesBack",
    savesList: "savesList",
    savesSearch: "savesSearch",
    name: "nameScreen",
    nameBack: "nameBack",
    nameForm: "nameForm",
    nameInput: "nameAsk",
    nameNote: "nameNote",
    waiting: "waitingScreen",
    waitingLine: "waitingLine",
    waitingSettings: "waitingSettings",
  };
  return Object.fromEntries(Object.entries(ids).map(([key, id]) => [key, byId(id)]));
}

// Rest is offered in play, out of a fight, to a screen that plays a seat (docs/heroes.md section 3: any seated
// player); the server says where a rest may be taken.
function canRest(state, meId) {
  if (!state || state.phase !== "play" || state.fight) return false;
  return (state.seats || []).some((seat) => meId && seat.played_by === meId);
}

// The interface sounds of this page (ui/ui-sounds.js): off while the page's sound is off.
function wireSounds(voice) {
  wireUiSounds({ target: document, sfx: pageSfx });
  pageSfx.setSoundOn(!voice.muted());
  voice.onMuted((muted) => pageSfx.setSoundOn(!muted));
}

// The game menu opened or closed: its own sound, and in play the table's pause.
function menuChanged(open, pause) {
  pageSfx.play(open ? "open" : "close");
  pause.changed();
}

// The game menu's parts on this page: its entries' screens, the host's Save and Load (owner, 2026-11-22), rests.
function gameMenuOptions({ states, me, post, settings, voice, log, menus, pause }) {
  return {
    root: byId("gamemenu"),
    list: byId("gameMenuList"),
    buttons: [byId("menuBtn"), byId("lobbyMenu")],
    settings,
    mute: byId("muteBtn"),
    muted: () => voice.muted(),
    isHost: () => isHost(states.latest, me.id),
    onMainMenu: () => {
      log.toggle(false);
      menus.toTitle();
    },
    onSave: async () => {
      const answer = await post("save", {});
      toast(answer.ok ? `Saved: ${answer.data.slot.name}` : answer.error, { calm: answer.ok });
    },
    onLoad: () => {
      log.toggle(false);
      menus.toSaves(); // the Load screen; the game waits, paused, as it does at the title
    },
    inPlay: () => Boolean(states.latest && states.latest.phase === "play"),
    canRest: () => canRest(states.latest, me.id),
    onChange: (open) => menuChanged(open, pause),
    onRest: async (kind) => {
      await pause.whenSent(); // the menu just closed: the table goes on before the rest is asked for
      const answer = await post("rest", { kind });
      if (!answer.ok) toast(answer.error);
    },
  };
}

export function makePageMenus({ states, me, post, settings, voice, log, refresh }) {
  const entered = makeEntered(tabStore());
  if (enteredFromUrl(globalThis.location && location.search)) entered.set(true);
  const menus = makeMenus({
    nodes: menuNodes(),
    me,
    latest: () => states.latest,
    post,
    ask: confirmAt,
    toast,
    settings,
    entered,
    refresh: () => {
      refresh();
      pause.changed(); // Continue and Leave game change the view: the host at the title keeps the game paused
    },
  });
  const pause = makePagePause({ post, me, isHost: () => isHost(states.latest, me.id), root: byId("paused") });
  const gameMenu = makeGameMenu(gameMenuOptions({ states, me, post, settings, voice, log, menus, pause }));
  wireMenuKeys({
    target: globalThis,
    menus,
    gameMenu,
    settings,
    confirmOpen: () => !byId("confirm").hidden,
    drawer: {
      isOpen: () => document.body.classList.contains("log-open"),
      close: () => log.toggle(false),
    },
  });
  pause.attach({ view: menus.view, gameMenu, settings });
  wireSounds(voice);
  return {
    view: menus.view,
    latest(state, before) {
      menus.latest(state, before);
      pause.take(state);
    },
    pauseChanged: pause.changed,
  };
}
