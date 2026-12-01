// window.dm: a look into this screen for scripted checks (tools/playthrough/play.py, through `eye eval`), and a way
// to click the board the way a player does (a pointer press and release on the canvas at a square or a figure, so
// the click goes through the board's own picking, the click rules and the confirm). It changes nothing by itself.
//
//   installProbe({me, states, timeline, boardView, holds, lastHeard()})
//   dm.me() dm.latest() dm.shown() dm.heard()   who this screen is, its two states, the last seq it played
//   dm.idle()                                   nothing playing, nothing waiting, the board settled
//   dm.text(selector)                           the visible text of an element (the turn bar, the subtitle...)
//   dm.at(cell, h) / dm.figureAt(id)            a square (at height h) or a figure on the screen, in CSS pixels
//   dm.onScreen(cell)                           whether that square is on the screen
//   dm.pick(cell)                               what a click on that square's screen point would hit
//   dm.click(cell) / dm.clickFigure(id)         press and release there; {x, y} or null when it is off screen
//   dm.answer(yes)                              answer the open confirm (Go / Stay)
//   dm.point(cell, h) / dm.pointFigure(id)      move the pointer there (no press): the hover light and label show;
//                                               dm.point(null) moves it off the board. dm.tip() the label's text;
//                                               dm.square() the cell the walk square is on (null: none drawn)
//   dm.key(key, down)                           a key going down (true) or up (false) on the page: W A S D Q E
//   dm.look(cell, yaw, tilt)                    turn the camera (degrees) around a square, at once
//   dm.pan(cell)                                move the camera's look point to a square (as a drag would)
//   dm.frameFight(how)                          the fight's camera frames all fighters now, as a turn ("turn") or a
//                                               fight's start ("start") would; false outside a fight
//   dm.errors()                                 the board's error lines
//   dm.view() / dm.clipOf(id)                   the camera's view {x, y, yaw, tilt, dist}; a figure's clip (null:
//                                               not on the board)
//   dm.critters()                               the critters on the board [{id, kind, x, z, moving, shown}]
//   dm.hold(kinds), dm.held(), dm.release()     hold each line / roll on screen until released (play/holds.js)
//   dm.moments(since)                           what the screen showed as each beat began
//   dm.now()                                    the beat playing now {seq, kind} or null
//   dm.fault()                                  the fault line on screen (the board could not start), or ""

function press(canvas, point) {
  const box = canvas.getBoundingClientRect();
  const init = {
    clientX: box.left + point.x,
    clientY: box.top + point.y,
    button: 0,
    pointerId: 1,
    bubbles: true,
  };
  canvas.dispatchEvent(new PointerEvent("pointerdown", init));
  canvas.dispatchEvent(new PointerEvent("pointerup", init));
  return { x: point.x, y: point.y };
}

function hover(canvas, point) {
  const box = canvas.getBoundingClientRect();
  if (!point) return canvas.dispatchEvent(new PointerEvent("pointerleave", { bubbles: false }));
  const init = { clientX: box.left + point.x, clientY: box.top + point.y, pointerId: 1, bubbles: true };
  canvas.dispatchEvent(new PointerEvent("pointermove", init));
  return { x: point.x, y: point.y };
}

function visible(selector) {
  const node = document.querySelector(selector);
  if (!node || node.hidden || node.closest("[hidden]")) return "";
  return node.innerText.trim();
}

export function installProbe({ me, states, timeline, boardView, holds, lastHeard, music = null }) {
  const canvas = document.getElementById("board");
  const inside = (p) => p && p.x >= 0 && p.y >= 0 && p.x <= canvas.clientWidth && p.y <= canvas.clientHeight;
  window.dm = {
    me: () => ({ ...me }),
    latest: () => states.latest,
    shown: () => states.shown,
    music: () => (music ? music.state() : null),
    heard: lastHeard,
    idle: () => !timeline.current() && !timeline.waiting() && !boardView.settled(),
    text: visible,
    at: (cell, h = 0) => boardView.screenOf(cell, h),
    figureAt: (id) => boardView.figurePoint(id),
    pick(cell) {
      const point = boardView.screenOf(cell, 0);
      return inside(point) ? boardView.objectAt(point.x, point.y) : null;
    },
    onScreen: (cell) => Boolean(inside(boardView.screenOf(cell, 0))),
    click(cell) {
      const point = boardView.screenOf(cell, 0);
      return inside(point) ? press(canvas, point) : null;
    },
    clickFigure(id) {
      const point = boardView.figurePoint(id);
      return inside(point) ? press(canvas, point) : null;
    },
    point: (cell, h = 0) => hover(canvas, cell ? boardView.screenOf(cell, h) : null),
    pointFigure: (id) => hover(canvas, boardView.figurePoint(id)),
    tip: () => visible("#hoverTip"),
    square: () => boardView.square(),
    key(key, down = true) {
      document.dispatchEvent(new KeyboardEvent(down ? "keydown" : "keyup", { key, bubbles: true }));
      return true;
    },
    answer(yes) {
      const root = document.getElementById("confirm");
      if (root.hidden) return false;
      root.querySelector(yes ? "button.gold" : "button.plain").click();
      return true;
    },
    look: (cell, yaw, tilt) => boardView.lookFrom(cell, yaw, tilt),
    pan: (cell) => boardView.panTo(cell),
    frameFight: (how) => boardView.frameFight(how),
    errors: () => boardView.errors(),
    view: () => boardView.cameraView(),
    clipOf: (id) => boardView.clipOf(id),
    critters: () => boardView.critters(),
    hold: (kinds) => holds.set(kinds),
    held: holds.held,
    release: holds.release,
    moments: holds.moments,
    fault: () => visible("#fault"),
    now() {
      const beat = timeline.current();
      return beat ? { seq: beat.seq, kind: beat.kind } : null;
    },
  };
}
