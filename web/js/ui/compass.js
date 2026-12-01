// A small compass on the board: its needle points north on screen and turns with the camera (owner, 2026-11-22:
// "the map should keep the directions correct if I rotate").
//
//   needleTurn(yaw) -> degrees clockwise the needle is turned (yaw: the camera's, radians; 0 looks north)
//   makeCompass(el, yaw()) -> starts turning el every frame

export function needleTurn(yaw) {
  return Math.round((yaw * 180) / Math.PI);
}

export function makeCompass(el, yaw) {
  let shown = null;
  function frame() {
    const turn = needleTurn(yaw());
    if (turn !== shown) el.style.setProperty("--turn", `${turn}deg`);
    shown = turn;
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}
