// The menu backdrop, wired (docs/SPEC.md 5b): for each view the page shows, the old game's picture (ui/menu-art.js),
// the embers over it (ui/embers.js) and the title music (play/music.js). On the menu screens and the party screen
// all three; in play the picture hides, the embers stop and the music fades out; the boot screen leaves the music
// as it is. The embers also stop while the tab is hidden. A browser plays no sound before a click or a key, so the
// first of either lets the music start (music.unlock tries again; it does nothing once it plays).
//
//   MUSIC_VIEWS
//   makeBackdrop({art, embers, music, doc, target}) -> {show(view)}

import { artOf } from "./menu-art.js";

export const MUSIC_VIEWS = new Set(["title", "stories", "name", "waiting", "lobby"]);

export function makeBackdrop({ art, embers, music, doc = document, target = globalThis }) {
  let view = "boot";
  const embersOn = () => artOf(view) !== null && !doc.hidden;

  doc.addEventListener("visibilitychange", () => embers.run(embersOn()));
  target.addEventListener("pointerdown", () => music.unlock(), true);
  target.addEventListener("keydown", () => music.unlock(), true);

  return {
    show(next) {
      view = next;
      art.show(view);
      embers.run(embersOn());
      if (MUSIC_VIEWS.has(view)) music.want(true);
      else if (view === "play") music.want(false);
    },
  };
}
