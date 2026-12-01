// What is under the pointer on the board, and what its clicks ask for (the pointer's part of ui/board-view.js). The
// hover finds a figure or a thing on the ground (figures.hover) first, else a door, a way out or a named object
// (board.hover), else the ground ({kind: "ground", cell, walkable}: ui/walkable.js); it lights up and the rest goes
// dark, and the walk square shows only on plain ground a hero can walk to, never while an entry is chosen (the
// critic: a click then walks nowhere). A left click becomes {cell, figure, item,
// x, y} for ui/clicks.js; a right click (a right press that did not move: a right drag turns the camera) becomes
// what is under the pointer for the game's menu (docs/action-panel.md section 5.2).
//
//   hoverAt(live, px, py) -> found | null      live: board-view.js's {board, figures, shown, canvas, aiming()};
//     px null: clear; aiming(): an entry of the panel is chosen
//   wireBoardClicks(live, canvas, {onPick(pick), onMenu?({found, x, y})}) -> clicked(hit, button)   the board's
//     onClick; x, y: the pointer in the window

import { exitsOfZone, nameOfCell } from "./cells.js";
import { exitAt, shutWhy } from "./clicks.js";
import { wayOut } from "../board/diorama/hints.js";
import { knownThing, walkSquare, walkableAt } from "./walkable.js";

export function hoverAt(live, px, py) {
  if (!live.board) return null;
  const found = withShut(live, pointedAt(live, px, py));
  const aiming = live.aiming && live.aiming(); // an entry is chosen: a click walks nowhere, so no walk square
  live.square = aiming ? null : walkSquare(found, live.board.zone()); // only plain ground a hero can walk to
  live.board.setHover(live.square);
  return found;
}

function pointedAt(live, px, py) {
  if (px === null || px === undefined) {
    live.board.setArea(null);
    live.figures.hover(null);
    live.board.hover(null);
    return null;
  }
  const mine = live.figures.hover(px, py);
  if (mine) {
    live.board.hover(null); // the board's own pointer handler lit what is behind the figure
    return mine;
  }
  const thing = live.board.hover(px, py);
  if (thing && knownThing(thing, live.board.zone(), live.shown)) return thing;
  if (thing) live.board.hover(null); // never seen: it stays dark and nameless
  const cell = live.board.groundCellAt ? live.board.groundCellAt(px, py) : live.board.cellAt(px, py);
  if (!cell) return null;
  const walkable = walkableAt(live.board.zone(), live.shown, cell);
  const way = walkable ? null : exitAt(exitsOfZone(live.board.zone()), cell, live.shown);
  if (way) return wayOutThing(live.board.zone(), way); // the well's own stones (play-2 finding 7)
  return { kind: "ground", cell, walkable };
}

// A way out that cannot be taken now carries why (`shut`): the cursor and the label show the barred circle.
function withShut(live, found) {
  if (!found || found.kind !== "exit") return found;
  const way = exitAt(exitsOfZone(live.board.zone()), found.cell, live.shown);
  const shut = way ? shutWhy(way, live.shown) : null;
  return shut ? { ...found, shut } : found;
}

// A way out named as the board names it (diorama/hints.js): its object's name, else its label.
function wayOutThing(zone, way) {
  const thing = (zone.objects || {})[nameOfCell(way.cell)];
  return { kind: "exit", cell: way.cell, name: thing ? thing.name : way.to, hint: wayOut(way.to) };
}

// A right click at `pointer` (window pixels): what it is on, as the hover finds it (a figure, a thing, a door, the
// ground), for the game's menu.
function menuAt(live, pointer, onMenu) {
  if (!onMenu || !live.board) return;
  const box = live.canvas.getBoundingClientRect();
  onMenu({ found: hoverAt(live, pointer.x - box.left, pointer.y - box.top), ...pointer });
}

export function wireBoardClicks(live, canvas, { onPick, onMenu }) {
  let pointer = { x: 0, y: 0 };
  canvas.addEventListener("pointerup", (event) => (pointer = { x: event.clientX, y: event.clientY }));
  return function clicked(hit, button) {
    if (button === 2) return menuAt(live, pointer, onMenu);
    if (button !== 0 || !hit) return;
    const figure = hit.kind === "figure" ? hit.id : null;
    onPick({ cell: hit.cell, figure, item: hit.kind === "item" ? hit.id : null, ...pointer });
  };
}
