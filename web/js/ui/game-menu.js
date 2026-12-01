// The game menu over a lobby or a game (docs/SPEC.md 5b): Esc (web/js/ui/menu-keys.js) or a menu button opens it.
// "Resume" closes it; "Settings" and "Key bindings" open the settings panel on its Sound and Keys tabs; "Sound: on
// / off" is the mute button's own click, so the corner button and this entry never disagree; "Leave game" (the
// host's only) takes this tab to the title; the game stays on the server, paused until he comes back (Continue). onChange(open) is told at
// every open and close: in play the whole table pauses while it (or the settings opened from it) is open
// (docs/SPEC.md 5b, Pause; play/pause.js), so Settings opens the panel before the menu closes. "Short rest" and "Long rest"
// (while canRest(): this screen plays a seat, out of a fight) ask the server for the rest (docs/heroes.md
// section 3). A click beside the box closes it.
//
//   makeGameMenu({root, list, buttons[], settings, mute, muted(), isHost(), onMainMenu(), canRest()?, onRest(kind)?,
//                 onChange(open)?, onSave()?, onLoad()?, inPlay()?})   Save game (the host, in play) and Load game
//                 (the host): owner, 2026-11-22
//     -> {open(), close(), isOpen(), act(action)}     action: "up" | "down" | "enter" | "close"

import { makeMenuList } from "./menu-list.js";
import { gameMenuEntries } from "./views.js";

// What each entry does. One that leaves the menu for another screen goes there first, then the menu closes: the
// pause never lets go between the two.
function choicesOf(options, { close, toSettings, paint }) {
  const { mute, onMainMenu, onSave = () => {}, onLoad = () => {}, onRest = () => {} } = options;
  const after = (first, then) => () => {
    first();
    then();
  };
  return {
    "resume": close,
    "save": after(close, onSave),
    "load": after(onLoad, close),
    "settings": () => toSettings("sound"),
    "keys": () => toSettings("keys"),
    "sound": after(() => mute.click(), paint),
    "main": after(onMainMenu, close),
    "rest-short": after(close, () => onRest("short")),
    "rest-long": after(close, () => onRest("long")),
  };
}

export function makeGameMenu(options) {
  const { root, list, buttons, settings, muted, isHost } = options;
  const inPlay = options.inPlay || (() => false);
  const canRest = options.canRest || (() => false);
  const onChange = options.onChange || (() => {});
  root.hidden = true;
  const isOpen = () => !root.hidden;
  const paint = () =>
    entries.render(gameMenuEntries({ host: isHost(), muted: muted(), rest: canRest(), play: inPlay() }));

  function close() {
    if (root.hidden) return;
    root.hidden = true;
    onChange(false);
  }

  function toSettings(tab) {
    settings.open(tab);
    close();
  }

  const choices = choicesOf(options, { close, toSettings, paint });
  const entries = makeMenuList(list, (id) => choices[id]());

  function open() {
    paint();
    root.hidden = false;
    entries.mark(0);
    onChange(true);
  }

  const actions = { up: () => entries.step(-1), down: () => entries.step(1), enter: entries.pick, close };
  for (const button of buttons) button.addEventListener("click", open);
  root.addEventListener("click", (event) => {
    if (event.target === root) close();
  });

  return {
    open,
    close,
    isOpen,
    act(action) {
      if (actions[action]) actions[action]();
    },
  };
}
