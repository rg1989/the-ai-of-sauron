// A mature act's interlude on screen (docs/notes/mature.md, point 6): while the shown snapshot's mature block has
// an interlude, its painted card covers the board full screen (the party cards, the lines and the controls stay on
// top of it), held through the reply's lines that follow the act; when the closing beat's state is shown the card
// fades and the board is back. A screen that reconnects in the middle of one gets the card from its hello's state.
//
//   makeInterlude(root) -> {render(shownState)}   root: #interlude, with a .il-back child

export function makeInterlude(root) {
  const back = root.querySelector(".il-back");
  let card = null;

  function render(state) {
    const open = state && state.mature && state.mature.interlude;
    const next = open && open.card ? open.card : null;
    if (next === card) return;
    card = next;
    if (next) back.style.backgroundImage = `url("${next}")`;
    root.classList.toggle("on", Boolean(next));
    root.hidden = !next;
    document.body.classList.toggle("interlude", Boolean(next));
  }

  return { render };
}
