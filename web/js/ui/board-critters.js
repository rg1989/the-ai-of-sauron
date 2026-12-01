// The critters on the board (web/js/board/critters/, docs/decisions.md section 7), wired to the board view: they
// see the heroes where the figures draw them (mid-walk too) and are placed again for each game and zone shown.
//
//   startCritters(live) -> Promise      live: board-view's {board, figures, shown}; sets live.critters
//   showCritters(live, state)           after the zone of `state` stands on the board

function heroPoints(live) {
  const heroes = (live.shown?.figures || []).filter((f) => f.side === "hero" && f.zone === live.shown.zone);
  return heroes
    .map((f) => live.figures.where(f.id))
    .filter(Boolean)
    .map((at) => [at.x, at.z]);
}

export async function startCritters(live) {
  const { makeCritters } = await import("../board/critters/index.js");
  live.critters = makeCritters(live.board.stage, { heroes: () => heroPoints(live) });
}

export function showCritters(live, state) {
  if (live.critters) live.critters.show(state, live.board.zone());
}
