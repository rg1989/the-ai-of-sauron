// Settings > Voices, the host's (docs/SPEC.md 5b): the voice engine, as the server lists them: Kokoro (free, on
// this computer), ElevenLabs (paid, needs a key) or Off (text only). Every character keeps a voice of its own on
// each engine; the choice holds from the next line. The tab is service.js with this spec; only an engine with a
// key (ElevenLabs) has the key field.
//
//   makeVoicesTab({pane, post, get, toast}) -> {show()}

import { makeServiceTab } from "./service.js";

const ABOUT = {
  kokoro: "Free, made on the host's computer. A voice of its own for every character.",
  elevenlabs: "The best acting. Paid: every line uses your ElevenLabs credits.",
  off: "No voices: the story is told in text only.",
};

const SPEC = {
  what: "voice",
  lead: "Who speaks the lines. A change holds from the next line.",
  note: "The ElevenLabs key is kept on the host's computer and shown only as its first and last characters. A key from the environment is used when none was typed.",
  use: "Use this voice",
  about: ABOUT,
  listOf: (view) => ({ chosen: view.voice.chosen, items: view.voice.engines || [] }),
  fieldsOf: (item) => ({ model: false, address: false, key: item.key !== null && item.key !== undefined }),
  body({ chosen, edits }) {
    const voice = {};
    if (chosen) voice.chosen = chosen;
    if (edits.key) voice.key = edits.key;
    return { voice };
  },
};

export function makeVoicesTab({ pane, post, get, toast }) {
  return makeServiceTab({ pane, post, get, toast, spec: SPEC });
}
