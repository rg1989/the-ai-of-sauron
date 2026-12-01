// What scripted checks read and do on the board (play/probe.js): where a square or a figure is on the screen, a
// camera turn, the fight's camera now. Moved out of ui/board-view.js, which lists them.
//
//   addProbes(view, live, fightCamera)

import { turnTo } from "../board/camera.js";

export function addProbes(view, live, fightCamera) {
  view.screenOf = (cell, h = 0) => {
    const point = live.board && live.board.stage.project(cell[0] + 0.5, cell[1] + 0.5, h);
    return point ? { x: point.x, y: point.y } : null;
  };
  view.figurePoint = (id) => {
    const top = live.figures && live.figures.figureTop(id);
    const cell = live.cellOf(id);
    const foot = cell && view.screenOf(cell, 0);
    return top && foot ? { x: (top.x + foot.x) / 2, y: (top.y + foot.y) / 2 } : null;
  };
  view.lookFrom = (cell, yaw, tilt) => {
    if (!live.board) return false;
    live.board.focus(cell, 0);
    turnTo(live.board.rig, (yaw * Math.PI) / 180, (tilt * Math.PI) / 180, 0, performance.now());
    return true;
  };
  view.objectAt = (x, y) => (live.board ? live.board.objectAt(x, y) : null);
  view.panTo = (cell) => Boolean(live.board && live.board.focus(cell, 0) !== false);
  view.errors = () => [...(live.figures ? live.figures.errors() : []), ...(live.critters?.errors() || [])];
  view.critters = () => (live.critters ? live.critters.list() : []);
  view.cameraView = () => (live.board ? { ...live.board.view() } : null);
  view.clipOf = (id) => (live.figures ? live.figures.clipOf(id) : null);
  view.square = () => live.square || null;
  view.frameFight = (how = "turn") => Boolean(live.shown && fightCamera.now(live.shown, how));
}
