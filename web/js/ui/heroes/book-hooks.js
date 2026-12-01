// The spellbook's hooks, joined to the action panel (docs/action-panel.md section 5.3): a spell chosen in the book
// is the panel's chosen entry, exactly as a click on its tile makes it (ui/attacks.js choice.toggle); the window
// closes so the targeting cursor and the gold ring show, the panel is painted again, and when I play more than one
// seat the composer's picker moves to that hero's (outside a fight the panel shows the picked seat's hero). A click
// on the spell already chosen lets go of it, as its tile's second click does, and the book stays open. A spell
// aimed at the hero itself is cast as its tile's click casts it (play/controls.js onUse).
//
//   makeBookHooks({choice, latest(), picker, repaint(), close(), use(seat, item)})
//     -> {onChoose(heroId, item) -> chosen?, onUse(seat, item), held() -> {hero, id} | null}
//     for makeHeroWindows (hero-window.js); held: the chosen entry, so the book rings it

// The composer's picker (a <select> of my seats) on the seat of `hero`, as if I had picked it.
function pickSeatOf(picker, state, hero) {
  const seat = ((state && state.seats) || []).find((s) => s.hero === hero);
  if (!picker || !seat || picker.value === String(seat.id)) return;
  if (![...picker.options].some((option) => option.value === String(seat.id))) return;
  picker.value = String(seat.id);
  picker.dispatchEvent(new Event("change"));
}

export function makeBookHooks({ choice, latest, picker, repaint, close, use }) {
  return {
    onChoose(hero, item) {
      const chosen = choice.toggle(hero, item.id);
      if (chosen) close();
      if (chosen) pickSeatOf(picker, latest(), hero);
      repaint();
      return chosen;
    },
    onUse: (seat, item) => use(seat, item),
    held: () => (choice.held ? choice.held() : null),
  };
}
