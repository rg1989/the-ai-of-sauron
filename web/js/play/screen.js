// The play screen's two renders. render "latest" (the newest snapshot: the phase, the lobby, the composer and the
// floor, the action panel with End turn (ui/panel-view.js), the DM's ready replies, the thinking mark) and render "shown" (the beat being played: the board, the
// party cards, the initiative strip, the board's own turn ring). The strip is a picture of the fight, so it follows
// the beats: a figure is struck through when its burst plays, not when the server has decided it. The turn bar is
// a control, so its End turn and counts follow the newest state (contracts section 3), but it shows a turn only
// while the shown state is in a fight, and the fighter the screen shows (ui/turns.js barView; play-2 finding 4).
//
// Which section shows is the page's view (web/js/ui/views.js viewOf: the host's title over a game in play, a
// guest's waiting screen, ...); the parts render by the phase, so a play screen behind the title keeps the newest
// state and the board runs behind it. body[data-phase] is the server's phase, body[data-view] the view.
//
// The curtain (play/curtain.js): while it is down the board is not started and gets no shown state (the curtain
// keeps it); showNow is the curtain's rise: the board starts if it has not, and takes the state.
//
//   makeScreen({parts, meId(), viewOf(state)?, onView(view)?, curtain?}) -> {latest(state), shown(state),
//     showNow(state) -> the board's promise while it is busy, else null, started() -> the board has started}
//     parts: {lobby, composer, turnbar, hud, boardView, replies?}; viewOf: the phase by default; onView: told the
//     view at every render (the menu backdrop, ui/backdrop.js); replies: ui/replies.js makeReplies

import { byId } from "../ui/dom.js";
import { currentOf, turnView } from "../ui/turns.js";
import { panelView } from "../ui/panel-view.js";
import { repliesView } from "../ui/replies.js";
import { partyCards } from "../ui/seats.js";
import { renderParty } from "../ui/party.js";
import { MENU_VIEWS } from "../ui/views.js";

function setView(phase, view) {
  document.body.dataset.phase = phase;
  document.body.dataset.view = view;
  byId("lobby").hidden = view !== "lobby";
  byId("hud").hidden = view !== "play";
  byId("menus").hidden = !MENU_VIEWS.has(view);
}

function itemNamer(boardView) {
  return (id) => {
    const item = boardView.items && boardView.items[id];
    return item && item.name ? item.name : id.replace(/-/g, " ");
  };
}

const NO_CURTAIN = { isDown: () => false, keep: () => false };

// The shown state off the board, painted before the board hears the turn: the strip, the turn bar, the party cards.
function paintShown({ turnbar, boardView }, state, me, paintBar) {
  turnbar.strip(turnView(state, me));
  paintBar();
  renderParty(byId("party"), partyCards(state, me), itemNamer(boardView));
}

export function makeScreen({
  parts,
  meId,
  viewOf = (state) => state.phase,
  onView = () => {},
  curtain = NO_CURTAIN,
}) {
  const { lobby, composer, turnbar, hud, boardView, replies = null } = parts;
  let boardStarted = false;
  let newest = null;
  let seen = null;

  function paintBar() {
    if (!newest || newest.phase !== "play") return;
    turnbar.bar(panelView({ latest: newest, shown: seen || newest, meId: meId(), seat: composer.seat() }));
  }

  // Out of play (a New game's lobby, the menu): the turn bar is put away, so the panel lets go of the chosen entry
  // (ui/panel.js choice.scope) and a late beat of the old game paints no bar.
  function leavePlay() {
    if (newest) turnbar.bar(null);
    newest = null;
  }

  function startBoard() {
    if (boardStarted) return;
    boardStarted = true;
    boardView.start();
  }

  function latest(state) {
    const view = viewOf(state);
    setView(state.phase, view);
    onView(view);
    const live = view === "play" && !curtain.isDown(); // under the curtain nothing of the board runs
    if (boardStarted) boardView.setActive?.(live);
    if (state.phase !== "play") leavePlay();
    if (state.phase === "lobby") return lobby.render(state);
    if (state.phase !== "play") return;
    if (live) startBoard(); // never behind the title: nothing of a game loads before one is chosen
    boardView.setActive?.(live);
    composer.render(state);
    newest = state;
    paintBar();
    if (replies) replies.render(repliesView(state, meId()));
    hud.latest(state);
  }

  // The board hears the turn last: the fight's camera measures the page parts as they stand, so the strip, the
  // turn bar (my own turn's wide bar with its attacks) and the party cards are painted first (after-slice critic
  // finding 1: a hero's plate under her own turn bar).
  function shown(state) {
    if (state.phase !== "play") return;
    if (curtain.keep(state)) return; // the curtain is down: the board waits with this state
    showNow(state);
  }

  // The board takes the state now: a shown state while the curtain is up, or the curtain's rise. The board starts
  // here if the play view shows and it has not started. Behind the title it has not started and gets no state
  // (nothing waits in it for a start that may never come): it takes it when the play view shows.
  function showNow(state) {
    if (viewOf(newest || state) === "play") {
      startBoard();
      boardView.setActive?.(true);
    }
    if (boardStarted) boardView.show(state);
    seen = state;
    paintShown({ turnbar, boardView }, state, meId(), paintBar);
    if (!boardStarted) return null;
    boardView.turn(state.fight ? currentOf(state.fight) : null);
    return boardView.settled?.() ?? null;
  }

  return { latest, shown, showNow, started: () => boardStarted };
}
