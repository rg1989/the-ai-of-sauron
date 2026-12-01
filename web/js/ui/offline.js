// The cover over a lost connection (owner, 2026-11-22: "a proper overlay that blocks everything, says the connection
// was lost, retries, and goes on by itself once the server is back"). The event stream tries again by itself
// (net/stream.js); "Try again now" reopens it at once. A drop that mends within the grace shows nothing. While the
// cover is up the page says nothing else (ui/toast.js reads body.offline): no pile of "The server does not answer."
//
//   makeOffline(root, {graceMs, retry()}) -> {down(), up(), isDown()}

import { make, clear } from "./dom.js";

const GRACE_MS = 1500;

function paint(root, retry) {
  clear(root);
  const again = make("button", { className: "gold", text: "Try again now", attrs: { type: "button" } });
  again.addEventListener("click", retry);
  root.append(
    make("div", { className: "offline-box" }, [
      make("div", { className: "offline-spin", attrs: { "aria-hidden": "true" } }),
      make("h2", { text: "Connection lost" }),
      make("p", {
        text: "The game server does not answer. Trying again… The game goes on by itself once it is back.",
      }),
      again,
    ]),
  );
}

export function makeOffline(root, { graceMs = GRACE_MS, retry = () => {} } = {}) {
  let lost = false;
  let timer = null;
  root.hidden = true;
  paint(root, retry);
  const body = () => globalThis.document && document.body;

  function show(on) {
    root.hidden = !on;
    body()?.classList?.toggle("offline", on);
  }

  return {
    down() {
      if (lost) return;
      lost = true;
      timer = setTimeout(() => lost && show(true), graceMs);
    },
    up() {
      lost = false;
      clearTimeout(timer);
      show(false);
    },
    isDown: () => lost,
  };
}
