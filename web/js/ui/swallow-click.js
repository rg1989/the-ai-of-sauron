// The one click that follows a press the page has already used up (a left press beside the open right-click menu
// only closes the menu: docs/action-panel.md section 5.2). The browser still sends that click to the button under
// the pointer; a one-shot listener on the document, in the capture phase, stops it before any button sees it. It
// goes away after that click, or after a short time when no click comes (the button was let go off the window).
//
//   swallowClick(doc, timers) -> void     timers: {set(fn, ms) -> id, clear(id)}

export const SWALLOW_MS = 600;

export function swallowClick(doc, timers) {
  if (!doc || !doc.addEventListener) return;
  let timer = null;
  function done() {
    timers.clear(timer);
    if (doc.removeEventListener) doc.removeEventListener("click", stop, true);
  }
  function stop(event) {
    done();
    if (event.stopPropagation) event.stopPropagation();
    if (event.preventDefault) event.preventDefault();
  }
  doc.addEventListener("click", stop, true);
  timer = timers.set(done, SWALLOW_MS);
}
