// What a row of the right click's menu does (docs/action-panel.md section 5.2): it sends what the row says
// (ui/menu-rows.js, ui/menu-tile-rows.js), and the server answers; a refusal shows as a toast at the pointer, in
// the server's words. The page decides nothing here.
//
//   makeMenuRun({post, toast, confirm, say, startWords, open, use, sneak, choice, closeWindow, repaint, bookTile})
//     -> run(row, at) -> Promise
//     post(route, body) -> {ok, error?}   confirm(text, at) -> Promise<bool> (ui/confirm.js: a way out asks first)
//     say(text): the hero's words to the DM (the composer's say); startWords(text): they start in the text box
//     open(hero, view): a hero window; use(seat, item): an entry aimed at the hero itself; sneak(seat, on)
//     choice: ui/attacks.js makeAttackChoice; closeWindow(): the hero window, so the board shows; repaint(): the
//     panel and the pointer; bookTile(hero, id) -> the spell's tile in the open spellbook, or null

function keepSlot(choice, { hero, id, slot }) {
  if (slot !== undefined) choice.pickSlot(hero, id, slot);
}

export function makeMenuRun(deps) {
  const { post, toast, confirm, say, startWords, open, use, sneak, choice, closeWindow, repaint, bookTile } =
    deps;

  async function send(deed, at) {
    if (deed.ask && !(await confirm(deed.ask, at))) return;
    const answer = await post(deed.post, deed.body);
    if (!answer.ok) toast(answer.error, { at });
  }

  function choose(picked) {
    keepSlot(choice, picked);
    choice.pick(picked.hero, picked.id);
    closeWindow();
    repaint();
  }

  const isHeld = (spell) => {
    const held = choice.held ? choice.held() : null;
    return Boolean(held && held.hero === spell.hero && held.id === spell.id);
  };

  // A spell in the open book: its own click (it chooses, casts or asks "On whom?": heroes/spellbook-view.js). The
  // spell already chosen stays chosen (its click would let go of it): the window goes, the targeting cursor shows.
  function press(spell) {
    keepSlot(choice, spell);
    if (isHeld(spell)) {
      closeWindow();
      return repaint();
    }
    const tile = bookTile(spell.hero, spell.id);
    if (tile) tile.click();
  }

  const DEEDS = {
    post: (deed, at) => send(deed, at),
    say: (deed) => say(deed.say),
    talk: (deed) => startWords(deed.talk),
    open: (deed) => open(deed.open.hero, deed.open.view),
    use: (deed) => use(deed.use.seat, { id: deed.use.attack }),
    sneak: (deed) => sneak(deed.sneak.seat, deed.sneak.on),
    choose: (deed) => choose(deed.choose),
    press: (deed) => press(deed.press),
  };

  return async function run(row, at) {
    const deed = row.do || {};
    const kind = Object.keys(DEEDS).find((name) => deed[name] !== undefined);
    if (kind) await DEEDS[kind](deed, at);
  };
}
