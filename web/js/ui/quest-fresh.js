// The story drawer's button glows quietly while a newly pinned quest waits to be read, as the old game's quest
// book did (archive web/css/play/quests.css `#questsBtn.fresh`, web/js/play/quests.js; docs/notes/loose-ends.md
// piece 4h). It reads the snapshot's `quests`: an open quest whose id this page had not seen in this game makes the
// button "fresh"; opening the drawer ends it (seen). The first state the page renders, and the first of each new
// game, only tell what is known: a page that loads in mid-game does not glow. A quest done is no new quest.
//
//   makeQuestFresh(button) -> {render(state), seen()}

export function makeQuestFresh(button) {
  let game;
  let known = null; // the quest ids seen in this game; null before the first state

  function render(state) {
    if (!state) return;
    const open = (state.quests || []).filter((q) => q.state === "open").map((q) => q.id);
    const all = (state.quests || []).map((q) => q.id);
    if (known === null || state.game !== game) {
      const first = known === null;
      game = state.game;
      known = new Set(first ? all : []);
      if (first) return;
    }
    if (open.some((id) => !known.has(id))) button.classList.add("fresh");
    all.forEach((id) => known.add(id));
  }

  return { render, seen: () => button.classList.remove("fresh") };
}
