// While the DM thinks (the floor busy "dm"; owner, 2026-11-23: "show some sort of chat bubble with three dots ...
// as if it's typing while he's thinking"): the figure it answers (floor.who, game/table/addressed.py) shows typing
// dots on its raised name plate, and a typing bubble with its name, else "The DM", stands where the answer's words
// will come (css/thinking.css hides it while a line is shown there). The server holds the game meanwhile: no walk,
// no creature turn, no life round (game/table/floor.py). Everything comes from the latest snapshot, so every screen
// shows the same.
//
//   makeThinking({bubble, board: {thinking(id | null)}}) -> {render(state)}

export function makeThinking({ bubble, board }) {
  const who = bubble.querySelector(".who");

  function render(state) {
    const floor = state && state.phase === "play" ? state.floor : null;
    const on = Boolean(floor && floor.busy === "dm");
    const id = on ? floor.who || null : null;
    bubble.hidden = !on;
    if (on) who.textContent = nameOf(state, id) || "The DM";
    board.thinking(id);
  }

  return { render };
}

function nameOf(state, id) {
  const figure = (state.figures || []).find((f) => f.id === id);
  return figure ? figure.name : "";
}
