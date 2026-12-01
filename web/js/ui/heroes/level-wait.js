// The calm note that a level waits (the final play of The Invitation: level 3 came only after each player had made
// the level-2 choices, and nothing said so): when a hero's next level is due and held back by choices not made, the
// hero's sheet in the snapshot says so (`waiting`, game/rules/levels.py: "Level 3 is waiting: make your level 2
// choices first"), and the screen of the player who plays that hero shows it once, as a calm note. The sheet shows
// it too (sheet-lists.js waitingPart).
//
//   makeLevelWait(show(text), isMine(heroId)) -> {render(state)}

export function makeLevelWait(show, isMine) {
  const told = new Map(); // hero id -> the text told last ("" when none waits)
  return {
    render(state) {
      for (const figure of (state && state.figures) || []) {
        if (!figure.sheet || !isMine(figure.id)) continue;
        const text = figure.sheet.waiting || "";
        if (text && told.get(figure.id) !== text) show(text);
        told.set(figure.id, text);
      }
    },
  };
}
