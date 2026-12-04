// Holds for scripted looks (play/probe.js): a held line keeps its subtitle up and its speaker marked, a held roll
// keeps its card up, until the script has taken its screenshot and lets go. Off unless a script asks (dm.hold), so a
// player never meets it. Each played beat also leaves a "moment": what the screen showed just after it began (the
// subtitle, the speaking plate, the roll card, the turn bar), so a run can check every beat without a screenshot. A
// figure's line whose plate did not show yet (the camera still easing to an off-screen speaker) is looked at again
// a little later.
//
//   makeHolds() -> {voice(voice), dice(dice), player(player), set(kinds), held(), release(), moments()}

const MOMENT_MS = 250;
const LATER_MS = [900, 1600]; // a speaker's plate looked for again: the camera may still be easing to them
const KEEP = 400;

function textOf(selector) {
  const node = document.querySelector(selector);
  if (!node || node.hidden) return "";
  return node.innerText.replace(/\s+/g, " ").trim();
}

function momentOf(beat) {
  const subtitle = document.querySelector("#subtitle");
  return {
    seq: beat.seq,
    kind: beat.kind,
    by: beat.by || beat.who || beat.cue || "",
    subtitle: subtitle && subtitle.classList.contains("on") ? textOf("#subtitle") : "",
    speaking: textOf(".fig-plate.speaking"),
    roll: textOf("#rollcard"),
    title: textOf("#titlecard"),
    strip: textOf("#initiative"),
    bar: textOf("#turnbar"),
  };
}

function lookAgain(moment) {
  for (const ms of LATER_MS) {
    setTimeout(() => {
      if (!moment.speaking) moment.speaking = textOf(".fig-plate.speaking");
    }, ms - MOMENT_MS);
  }
}

export function makeHolds() {
  let kinds = new Set();
  let held = null;
  let letGo = null;
  let hideLater = null;
  const moments = [];

  function gate(beat) {
    if (!kinds.has(beat.kind)) return null;
    held = beat;
    return new Promise((resolve) => (letGo = resolve));
  }

  function release() {
    const go = letGo;
    held = null;
    letGo = null;
    if (hideLater) hideLater();
    hideLater = null;
    if (go) go();
    return Boolean(go);
  }

  return {
    voice: (voice) => ({
      ...voice,
      playLine(beat) {
        const wait = gate(beat);
        return wait ? wait.then(() => voice.playLine(beat)) : voice.playLine(beat);
      },
    }),
    dice: (dice) => ({
      show: dice.show,
      hide() {
        if (held && held.kind === "roll") hideLater = dice.hide;
        else dice.hide();
      },
    }),
    player: (player) => ({
      ...player,
      play(beat, ahead) {
        const playing = player.play(beat, ahead);
        setTimeout(() => {
          const moment = momentOf(beat);
          moments.push(moment);
          if (moments.length > KEEP) moments.shift();
          if (beat.kind === "line" && beat.by !== "narrator" && !moment.speaking) lookAgain(moment);
        }, MOMENT_MS);
        if (beat.kind !== "roll") return playing;
        const wait = gate(beat);
        return wait ? Promise.all([playing, wait]) : playing;
      },
      cancel(beat) {
        if (held === beat) release();
        player.cancel(beat);
      },
    }),
    set: (list) => (kinds = new Set(list || [])),
    held: () => (held ? { seq: held.seq, kind: held.kind, by: held.by || held.who || "" } : null),
    release,
    moments: (since = 0) => moments.filter((m) => m.seq > since),
  };
}
