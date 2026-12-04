// The one beat queue of the play screen. Pure: no DOM, no timers but the safety limit. Ported in idea from the old
// play/timeline.js: everything the server sends that happens at the table is one beat, and beats play strictly one
// at a time in seq order. A beat whose play() returns a promise holds the queue until it settles (a line until its
// voice ends, a roll card for its time, a cue until the board has shown it); any other beat applies at once.
//
//   createTimeline({play, done, cancel, limit, clock}) -> {push(beat), reset(seq), current(), waiting()}
//     play(beat, ahead)   show the beat; return a promise to hold the queue. ahead() -> the beats that wait
//                  behind it at that moment, in order, as a copy (the player looks ahead: play/player.js)
//     done(beat)   the beat has been played (the screen then shows its state and reports it heard)
//     cancel(beat) the beat held the queue past the limit: stop it (its voice, its card) before the next one plays
//     limit        ms: a beat never holds the queue longer than this (default LIMIT_MS). It is a last resort: every
//                  kind of beat ends by itself first (a voice that has not started in 20 s, then its length; a
//                  board step after its own cap; a card after its time), so it must not cut a voice that started
//                  late and then speaks
//     clock        the play clock (play/clock.js; the page's by default): while it is held (the table is paused,
//                  docs/SPEC.md 5b) no beat starts and the limit stands still; its release plays on in order
//   push(beat)     queue a beat; one with a seq already played or waiting is dropped
//   reset(seq)     a reconnect: drop what waits, and every beat up to seq (the hello's state already shows it)

import { playClock } from "./clock.js";

export const LIMIT_MS = 60000;

// Resolves true when the promise settles within ms of play time, false when the time ran out first.
function settleWithin(promise, ms, clock) {
  return new Promise((resolve) => {
    const timer = clock.setTimeout(() => resolve(false), ms);
    const end = () => {
      clock.clearTimeout(timer);
      resolve(true);
    };
    promise.then(end, end);
  });
}

function stop(cancel, beat) {
  try {
    cancel(beat);
  } catch (error) {
    console.error("a beat failed to stop", beat, error);
  }
}

function startPlay(play, beat, ahead) {
  try {
    return play(beat, ahead);
  } catch (error) {
    console.error("a beat failed to play", beat, error);
    return undefined;
  }
}

export function createTimeline({ play, done, cancel = () => {}, limit = LIMIT_MS, clock = playClock }) {
  let queue = [];
  let floor = -Infinity; // beats up to here are old: already played, or shown by a hello's state
  let playing = null;
  let epoch = 0; // grows on reset: a beat that was playing before it does not report done

  function finish(beat, beatEpoch) {
    if (beatEpoch !== epoch) return;
    playing = null;
    try {
      done(beat);
    } catch (error) {
      console.error("a played beat failed to finish", beat, error);
    }
  }

  function pump() {
    while (playing === null && queue.length && !clock.held()) {
      const beat = queue.shift();
      playing = beat;
      floor = Math.max(floor, beat.seq);
      const held = startPlay(play, beat, () => queue.slice());
      if (!held || typeof held.then !== "function") {
        finish(beat, epoch);
        continue;
      }
      const beatEpoch = epoch;
      settleWithin(held, limit, clock).then((inTime) => {
        if (!inTime && beatEpoch === epoch) stop(cancel, beat);
        finish(beat, beatEpoch);
        pump();
      });
    }
  }

  clock.onHold((held) => {
    if (!held) pump();
  });

  function push(beat) {
    if (typeof beat.seq !== "number" || beat.seq <= floor) return;
    if (queue.some((waiting) => waiting.seq === beat.seq)) return;
    queue.push(beat);
    queue.sort((a, b) => a.seq - b.seq);
    pump();
  }

  function reset(seq) {
    const active = playing;
    epoch += 1;
    queue = [];
    if (active) stop(cancel, active);
    playing = null;
    floor = seq;
  }

  return {
    push,
    reset,
    current: () => playing,
    waiting: () => queue.length,
  };
}
