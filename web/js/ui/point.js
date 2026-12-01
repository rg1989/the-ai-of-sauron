// Where a note about a click goes. A mouse click has the pointer's place. Enter or Space on a button fires a click
// with detail 0 at (0, 0), the top left corner of the screen; then the note goes to the top middle of the button.
// Read it before any await: the button's box is where it stands at the click.
//
//   pointOf(event, node) -> {x, y}

export function pointOf(event, node) {
  if (event.detail !== 0 || !node || !node.getBoundingClientRect) {
    return { x: event.clientX, y: event.clientY };
  }
  const box = node.getBoundingClientRect();
  return { x: box.left + box.width / 2, y: box.top };
}
