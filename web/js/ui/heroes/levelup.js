// The level-up card (docs/heroes.md sections 4 and 6; the old game's play/levelup.js): at the cue level_up the board
// raises a pillar of golden light on the hero's figure and the figure grows for a moment (board/figures/
// cue-level.js); a moment later this card comes with the new level, the hero's name and the lines of what it
// gains. One card a level, in turn. When choices wait (the hero's sheet.pending) and this screen plays the hero, the
// card asks for them with the generic picker and sends the level command; "Later" leaves them for the sheet's
// "Level up" button, which opens the same card with the picks only. Everybody else's card says who chooses. A card
// with nothing to choose goes by itself after a while, or at a click.
//
//   makeLevelUp({root, latest(), meId(), post, delay?, wait?}) -> {show(beat), openPicks(heroId), isOpen()}
//     beat: the level_up cue {who, level, gains[], picks}; wait(ms) -> Promise (tests: at once)

import { clear } from "../dom.js";
import { heroFigure } from "./who.js";
import { paintCard } from "./levelup-card.js";
import { playClock } from "../../play/clock.js";

const CARD_AT_MS = 600; // the figure grows, then the card comes (the old game's GROW_MS)
const STAY_MS = 4500;
const STAY_LINE_MS = 900;
const sleep = (ms) => playClock.wait(ms); // play time: it stands still while the table is paused

function wireEscape(target, dismiss) {
  target?.addEventListener?.(
    "keydown",
    (event) => {
      if (event.key !== "Escape" || !dismiss()) return;
      event.preventDefault?.();
      event.stopImmediatePropagation?.();
    },
    true,
  );
}

export function makeLevelUp({
  root,
  latest,
  meId,
  post,
  delay = CARD_AT_MS,
  wait = sleep,
  target = globalThis,
}) {
  const queue = [];
  let showing = null; // {entry, close}
  root.hidden = true;

  function next() {
    if (showing || !queue.length) return;
    const entry = queue.shift();
    let closed = false;
    const close = () => {
      if (closed) return;
      closed = true;
      showing = null;
      root.hidden = true;
      clear(root);
      next();
    };
    showing = { entry, close };
    const asks = paintCard(root, entry, { latest, meId, post, close });
    const lines = (entry.gains || []).length;
    if (!asks) wait(STAY_MS + STAY_LINE_MS * lines).then(close);
  }

  function clearAll() {
    queue.length = 0;
    if (showing) showing.close();
    else {
      root.hidden = true;
      clear(root);
    }
  }

  wireEscape(target, () => (showing ? (showing.close(), true) : false));

  async function show(beat) {
    const entry = { hero: beat.who, level: beat.level, gains: beat.gains || [], picks: Boolean(beat.picks) };
    await wait(delay);
    const state = latest?.();
    if (state && state.phase && state.phase !== "play") return;
    queue.push(entry);
    next();
  }

  function openPicks(heroId) {
    const figure = heroFigure(latest(), heroId);
    const pending = figure && figure.sheet.pending;
    if (!pending || (showing && showing.entry.hero === heroId)) return;
    queue.unshift({ hero: heroId, level: pending.level, gains: [], picks: true, picksOnly: true });
    next();
  }

  function render(state) {
    if (state && state.phase && state.phase !== "play") clearAll();
  }

  return { show, openPicks, render, isOpen: () => Boolean(showing) };
}
