// Plays one beat on this screen; the timeline (play/timeline.js) calls it one beat at a time and waits on what it
// returns.
//   line       the subtitle names the speaker, the speaker is marked on the board, the voice plays; it ends with
//              the voice (or its ms)
//   roll       the roll card, for ROLL_MS
//   cue        the board shows it (walk, attack, hit, drop, burst, flee, travel, ...): wait for figures.cue; a
//              level_up also brings the level-up card (levelUp.show), which stays after the beat; its `notes` (the
//              first turn's: what changed an initiative roll) are calm notes at the top
//   cutscene   on: the scene's painting opens; off: it goes. When, and what the board does meanwhile, is the
//              curtain's (play/staging.js, play/curtain.js)
//   toast      a short note at the top of the screen (the DM lost the thread, the game tripped); holds nothing
//   state      nothing to play: the timeline applies its state at once; its `notes` (a rest's "Roman: Arcane
//              Recovery: a level 1 slot back") are calm notes at the top (note(text)); a quest's note ("Quest done:
//              ...") is held until drained(): the session calls it when the reply has finished playing
// A beat waits first while the board is still busy with the one before (a zone loading, figures syncing), unless
// the curtain is down or a scene's painting is up: then the board is not there to wait for (play/staging.js). Only
// the beat the timeline plays now may start: when the timeline gives up on a beat (cancel), its late start is
// dropped, its voice stops and its card goes, so two beats never play at once.
//
//   createPlayer({voice, subtitles, log, dice, cutscene, board, toast, speakerKind, levelUp?, note?, curtain?})
//     -> {play(beat, ahead?),   ahead() -> the beats that wait behind this one at that moment (play/timeline.js)
//     cancel(beat),
//     skip(),        ends the line being spoken
//     skipAll(),     ends it and every line and roll card after it, unvoiced (still in the story log), until the
//                    reply has played (drained): the Skip button and Shift+N (owner, 2026-11-22)
//     drained()}   toast(text): ui/toast.js; drained(): nothing more waits to play: the held quest notes show
//     speakerKind(by) -> "narrator" | "player" | "figure"   (a hero's line is its player's own words)
//     board: {settled() -> Promise | null, frame(beat), speaking(id | null), cue(beat) -> Promise}

import { ROLL_MS } from "./timing.js";
import { playClock } from "./clock.js";
import { makeHeldNotes, questNoteText } from "../ui/quest-note.js";
import { makeStaging } from "./staging.js";

const wait = (ms) => playClock.wait(ms); // play time: it stands still while the table is paused
// A roll card for ROLL_MS (none while skipping all), then it goes if it is still the beat that plays.
async function playRoll(dice, beat, rushing, still) {
  dice.show(beat);
  if (!rushing) await wait(ROLL_MS);
  if (still()) dice.hide();
}

// What a cue shows off the board: a level-up's card (it stays after the beat; ui/heroes/levelup.js) and its notes.
function cueCards({ levelUp, note }, beat) {
  if (beat.cue === "level_up" && levelUp) levelUp.show(beat);
  if (note) for (const line of beat.notes || []) note(line);
}

// A cue on the board (a level-up: the pillar of light there, and its card a moment later).
function playCue(deps, beat) {
  cueCards(deps, beat);
  return deps.board.cue(beat);
}

// Who speaks: marked on the board, and in a cutscene their face over the painting (ui/cutscene.js).
function markSpeaker(board, cutscene, beat, kind) {
  board.speaking(kind === "narrator" ? null : beat.by);
  if (cutscene.active?.()) cutscene.speak(beat);
}

// What stands between a beat and the board (a scene's painting, the curtain): play/staging.js.
function stagingOf(deps, playNow, isLive) {
  const { cutscene, curtain, board } = deps;
  return makeStaging({ cutscene, curtain, board, playNow, isLive, offBoard: (beat) => cueCards(deps, beat) });
}

export function createPlayer(deps) {
  const { voice, subtitles, log, dice, cutscene, board, toast, speakerKind, note } = deps;
  let live = null; // the beat the timeline plays now
  let rushing = false; // skipAll: what waits now plays at once, unvoiced
  const quests = makeHeldNotes((text) => note && note(text)); // shown when the reply has played (drained)

  function playLine(beat) {
    const kind = speakerKind(beat.by);
    subtitles.show(beat, kind);
    log.add(beat, kind);
    markSpeaker(board, cutscene, beat, kind);
    const spoken = rushing ? Promise.resolve() : voice.playLine(beat);
    return spoken.finally(() => {
      cutscene.quiet?.();
      if (live === beat) board.speaking(null);
      subtitles.done(beat);
    });
  }

  function playNow(beat) {
    board.frame(beat);
    if (beat.kind === "line") return playLine(beat);
    if (beat.kind === "roll") return playRoll(dice, beat, rushing, () => live === beat);
    if (beat.kind === "cue") return playCue(deps, beat);
    if (beat.kind === "toast" && toast) toast(beat.text);
    if (beat.kind === "state" && note) for (const line of beat.notes || []) note(line);
    const quest = questNoteText(beat);
    if (quest) quests.hold(quest);
    return undefined;
  }

  const staging = stagingOf(deps, playNow, (beat) => live === beat);

  function play(beat, ahead) {
    live = beat;
    return staging.play(beat, ahead);
  }

  function cancel(beat) {
    if (live !== beat) return;
    live = null;
    if (beat.kind === "line") voice.stop();
    if (beat.kind === "roll") dice.hide();
  }

  function reset() {
    live = null;
    rushing = false;
    quests.clear();
    voice.stop();
    dice.hide();
    board.speaking(null);
    cutscene?.reset?.();
  }

  function skipAll() {
    rushing = true;
    voice.skip();
  }

  function drained() {
    rushing = false;
    quests.flush();
    staging.drained();
  }

  return { play, cancel, reset, skip: () => voice.skip(), skipAll, drained };
}
