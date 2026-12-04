// The curtain: one rule of order for every screen of the game (owner, 2026-12-01: "It should have been done in
// order, saving the resources for when they're needed. It should have felt smooth. And it should be throughout the
// whole campaign, the whole game. Always."). The board is the last thing to load, and nothing shows it, or the
// controls over it, before it stands.
//
// While the curtain is down the board gets no state: nothing of it loads, draws or moves, and the play screen's
// controls are put away (body.curtain, css/cutscene.css). It is down
//   - from a game's first beat until the first thing that game shows (play/session.js, play/player.js): a new game
//     opens on its intro's painting and a loaded one on its board, never on the controls over an empty screen;
//   - while a cutscene's painting is up, and on from one scene to the next (play/player.js).
// When it rises, the board takes the newest state it waited with (its zone loads only now, if it has none), and the
// rise ends when the board stands: only then does the painting go and do the controls come back.
//
//   makeCurtain({show(state) -> Promise | null, onChange(down)?}) -> {down(), isDown(), keep(state) -> boolean,
//     rise() -> Promise, behind(work) -> Promise | undefined}
//     behind(work): do `work` with the curtain down and raise it after, so what `work` paints comes with the board
//     (the play view's first showing on this page: main.js); a curtain that is down already is left as it is
//     show(state): give the board this state; a promise while the board is busy with it
//     keep(state): true when the curtain is down: it took the state, and the board must not get it now
//     onChange(down): the curtain went down (true), or it is up and the board stands (false)
//   makePageCurtain({boardView, screen(), latest(), body?}) -> the page's curtain (main.js): body.curtain while it
//     is down and the board held still under it; when it is up, the newest state is painted again, so the board
//     runs again if the play view shows. screen() -> play/screen.js (made after the curtain); latest() -> the
//     newest state

export function makeCurtain({ show, onChange = () => {} }) {
  let down = false;
  let kept = null; // the newest state the board waits with
  let turn = 0; // grows when the curtain goes down or starts to rise: a rise that was overtaken tells nothing

  function lower() {
    turn += 1;
    if (down) return;
    down = true;
    onChange(true);
  }

  function keep(state) {
    if (!down) return false;
    kept = state;
    return true;
  }

  async function rise() {
    if (!down) return;
    const mine = ++turn;
    const state = kept;
    kept = null;
    down = false; // the board takes states again, the one it waited with first
    const busy = state ? show(state) : null;
    if (busy) await busy;
    if (mine === turn) onChange(false);
  }

  function behind(work) {
    if (down) return void work();
    lower();
    work();
    return rise();
  }

  return { down: lower, isDown: () => down, keep, rise, behind };
}

export function makePageCurtain({ boardView, screen, latest, body = document.body }) {
  return makeCurtain({
    show: (state) => screen().showNow(state),
    onChange(down) {
      body.classList.toggle("curtain", down);
      if (down) boardView.setActive?.(false);
      else if (latest()) screen().latest(latest());
    },
  });
}
