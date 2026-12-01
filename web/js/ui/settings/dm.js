// Settings > DM, the host's (docs/SPEC.md 5b): the brain the DM thinks with. The providers as the server lists them
// (GLM, Claude, OpenAI, Gemini, Custom): each with its model (the server's value, typed over to change it), its API
// key, and for Custom its address. The choice holds from the DM's next answer. The tab is service.js with this spec.
//
//   makeDmTab({pane, post, get, toast}) -> {show()}

import { makeServiceTab } from "./service.js";

const ABOUT = {
  glm: "Z.AI's GLM, on the flat plan. The game's own DM.",
  claude: "Anthropic's Claude. Paid for each answer.",
  openai: "OpenAI's GPT models. Paid for each answer.",
  gemini: "Google's Gemini. Paid for each answer.",
  custom: "Any OpenAI-compatible address: Ollama or LM Studio on this computer, or OpenRouter.",
};

const SPEC = {
  what: "brain",
  lead: "Who runs the game: the brain the Dungeon Master thinks with. A change holds from the DM's next answer.",
  note: "API keys are kept on the host's computer and shown only as their first and last characters. A key from the environment is used when none was typed.",
  use: "Use as the DM",
  about: ABOUT,
  listOf: (view) => ({ chosen: view.brain.chosen, items: view.brain.providers || [] }),
  fieldsOf: (item) => ({
    model: true,
    address: item.id === "custom",
    key: item.key !== null && item.key !== undefined,
  }),
  body({ id, chosen, edits }) {
    const brain = {};
    if (chosen) brain.chosen = chosen;
    if (Object.keys(edits).length) brain.provider = { id, ...edits };
    return { brain };
  },
};

export function makeDmTab({ pane, post, get, toast }) {
  return makeServiceTab({ pane, post, get, toast, spec: SPEC });
}
