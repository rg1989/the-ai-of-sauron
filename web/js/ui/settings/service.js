// One tab of the host's server settings (docs/SPEC.md 5b): Settings > DM (the brain's providers) and Settings >
// Voices (the voice engines) are both this, each with its own spec (dm.js, voices.js). It reads GET /api/settings
// each time it opens, lists the choices as the server gives them, and changes them with POST /api/settings:
//
// - a click on a choice opens it below the list (its fields, Use, Test, Save); the one in use is marked;
// - "Use" (spec.use: "Use as the DM", "Use this voice") makes the open choice the one in use at once; a choice
//   that is not ready reads "not set up" and cannot be used until its key is saved;
// - the open choice's fields: a model and an address (as the spec says), and the API key: a password field that
//   always starts empty, "set" or "not set" beside it; a typed key is sent once with Save and the field emptied;
// - Save sends exactly what changed and nothing when nothing did ("Nothing to save."); never an empty key;
// - Test (POST /api/settings_test {what, id}) saves what was typed first, then shows "Works (1.2 s)" or the reason.
//
//   makeServiceTab({pane, post, get, toast, spec}) -> {show()}
//     spec: {what, lead, note, use, about: {id: text}, listOf(view) -> {chosen, items}, fieldsOf(item) -> {model,
//            address, key}, body({id, chosen?, edits}) -> the POST body}

import { make, clear } from "../dom.js";
import { lead, note } from "./parts.js";
import { choiceButton, makeEditor, resultOf, tagOf } from "./service-parts.js";

const NOT_READ = "The settings could not be read. Is the game's server running?";

// The list and the editor on the pane, from at.view.
function makeBoard(pane, spec, at, actions) {
  const listed = () => spec.listOf(at.view);
  const itemOf = (id) => listed().items.find((item) => item.id === id) || null;

  function markChoices() {
    const { chosen } = listed();
    for (const button of at.buttons) {
      const item = itemOf(button.dataset.id);
      button.classList.toggle("in-use", item.id === chosen);
      button.classList.toggle("open", item.id === at.openId);
      button.setAttribute("aria-pressed", item.id === at.openId ? "true" : "false");
      button.querySelector(".choice-tag").textContent = tagOf(item, chosen);
    }
  }

  function openEditor(slot) {
    at.editor = makeEditor(itemOf(at.openId), listed().chosen, spec, actions);
    clear(slot);
    slot.append(at.editor.node);
  }

  function open(id) {
    if (id === at.openId) return;
    at.openId = id;
    markChoices();
    openEditor(pane.querySelector(".editor-slot"));
  }

  function paint() {
    clear(pane);
    const { chosen, items } = listed();
    if (!itemOf(at.openId)) at.openId = chosen;
    at.buttons = items.map((item) => choiceButton(item, open));
    const slot = make("div", { className: "editor-slot" });
    pane.append(lead(spec.lead), make("div", { className: "choices" }, at.buttons), slot, note(spec.note));
    markChoices();
    if (itemOf(at.openId)) openEditor(slot);
  }

  return { paint, itemOf };
}

// What the editor's buttons do: Save, Use and Test, each a request to the server.
function makeCommands({ post, get, toast, spec, at, board }) {
  async function viewAfter(answer) {
    const data = answer.data;
    return data && data[spec.what] ? data : await get("/api/settings");
  }

  // Send one change; true when the server took it. The key field is emptied whatever the answer.
  async function send(change, done) {
    const answer = await post("settings", spec.body(change));
    at.editor.emptyKey();
    if (!answer.ok) {
      at.editor.say(answer.error || "The server did not take it.");
      return false;
    }
    const view = await viewAfter(answer);
    if (view && view[spec.what]) at.view = view;
    board().paint();
    at.editor.say(done);
    toast(done, { calm: true });
    return true;
  }

  // Save what was typed; true when the server took it or nothing changed (quiet unless the player pressed Save).
  async function save(event) {
    const edits = at.editor.edits();
    if (Object.keys(edits).length) return send({ id: at.openId, edits }, "Saved.");
    if (event) at.editor.say("Nothing to save.");
    return true;
  }

  // Make the open choice the one in use, with what was typed into its fields.
  async function use(id) {
    const item = board().itemOf(id);
    if (!item || !item.ready) return;
    await send({ id, chosen: id, edits: at.editor.edits() }, `${item.name || id} is in use now.`);
  }

  async function test() {
    at.editor.told("Testing...");
    if (!(await save(null))) return at.editor.told("");
    const answer = await post("settings_test", { what: spec.what, id: at.openId });
    at.editor.told(resultOf(answer));
    return undefined;
  }

  return { save, use, test };
}

export function makeServiceTab({ pane, post, get, toast, spec }) {
  const at = { view: null, openId: null, editor: null, buttons: [] };
  let board = null;
  const actions = makeCommands({ post, get, toast, spec, at, board: () => board });
  board = makeBoard(pane, spec, at, actions);

  async function show() {
    clear(pane);
    pane.append(lead("Reading the settings..."));
    const view = await get("/api/settings");
    if (!view || !view[spec.what]) {
      clear(pane);
      pane.append(lead(NOT_READ));
      return;
    }
    at.view = view;
    at.openId = null;
    board.paint();
  }

  return { show };
}
