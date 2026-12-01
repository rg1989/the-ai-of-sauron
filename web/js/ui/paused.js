// The paused mark over the board (docs/SPEC.md 5b, Pause): while another player has the game menu open, this screen
// shows a plain "Paused: Roman opened the menu" in the middle of the board; the host's screen has "Resume for
// everyone" under it. It catches no click but its button's: the camera still moves under it.
//
//   makePausedView({root, onResume()}) -> {render({show, text, resume})}

import { make, clear } from "./dom.js";

export function makePausedView({ root, onResume }) {
  root.hidden = true;

  function render(view) {
    clear(root);
    root.hidden = !view.show;
    if (!view.show) return;
    const children = [make("p", { className: "paused-text", text: view.text })];
    if (view.resume) {
      const button = make("button", {
        className: "gold",
        text: "Resume for everyone",
        attrs: { type: "button" },
      });
      button.addEventListener("click", onResume);
      children.push(button);
    }
    root.append(make("div", { className: "paused-box glass" }, children));
  }

  return { render };
}
