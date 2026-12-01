// The event stream (GET /events?client=<id>): "hello" once per connection ({me, state, log}), then a "beat" for
// each beat. EventSource reconnects by itself; the server sends a new hello then, and the screen starts over from
// its state.
//
//   openStream({hello(data), beat(data), down()}) -> {close(), reopen()}   reopen: a new connection at once (the
//                                                    offline cover's "Try again now")

import { clientId } from "./me.js";

function parse(event) {
  try {
    return JSON.parse(event.data);
  } catch (error) {
    console.error("an event that is not JSON", event.data, error);
    return null;
  }
}

export function openStream(on) {
  let source = connect(on);
  return {
    close: () => source.close(),
    reopen() {
      source.close();
      source = connect(on);
    },
  };
}

function connect(on) {
  const source = new EventSource(`/events?client=${encodeURIComponent(clientId())}`);
  source.addEventListener("hello", (event) => {
    const data = parse(event);
    if (data) on.hello(data);
  });
  source.addEventListener("beat", (event) => {
    const data = parse(event);
    if (data) on.beat(data);
  });
  source.addEventListener("error", () => {
    if (on.down) on.down();
  });
  return source;
}
