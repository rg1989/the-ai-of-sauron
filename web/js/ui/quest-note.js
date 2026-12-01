// The calm note of a quest, on every screen: "New quest: <name>" or "Quest done: <name>" for a quest_open or
// quest_done beat (a quiet state beat: game/table/stage_quests.py). It shows once the reply the beat came in has
// finished playing on this screen, never while the DM's line about the deed is still being spoken
// (docs/notes/loose-ends.md, piece 4g): the player holds it as it plays the beat (play/player.js) and the session
// lets it go when nothing more waits to play (play/session.js). A beat the hello's state already showed is never
// played, so it gives no note.
//
//   questNoteText(beat) -> "New quest: <name>" | "Quest done: <name>" | ""
//   makeHeldNotes(show(text)) -> {hold(text), flush()}   flush shows what is held, in order, once

const WORDS = { quest_open: "New quest", quest_done: "Quest done" };

function nameOf(data) {
  if (data.name) return data.name;
  const known = ((data.state && data.state.quests) || []).find((q) => q.id === data.quest);
  return (known && known.name) || data.quest || "";
}

export function questNoteText(beat) {
  if (!beat || beat.kind !== "state" || !WORDS[beat.what]) return "";
  const name = nameOf(beat);
  return name ? `${WORDS[beat.what]}: ${name}` : "";
}

export function makeHeldNotes(show) {
  const held = [];
  return {
    hold: (text) => held.push(text),
    flush: () => held.splice(0).forEach((text) => show(text)),
    clear: () => (held.length = 0),
  };
}
