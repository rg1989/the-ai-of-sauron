// The parts of a server settings tab (service.js): a choice in the list, the "Use" button, the editor of the open
// choice (its fields, Use, Test, Save and their lines) and the words of a test's answer.
//
//   choiceButton(item, open(id)) -> button          .choice, data-id; .off when not ready; .choice-key: its masked key
//   tagOf(item, chosen) -> "not set up" | "in use" | ""
//   makeEditor(item, chosen, spec, {save(event), test(), use(id)}) -> {node, edits(), emptyKey(), say(text),
//                                                                       told(text)}
//     edits(): what was typed that differs from the view: {model?, address?, key?} (never an empty key)
//   resultOf(answer) -> "Works (1.2 s)" | the reason

import { make } from "../dom.js";
import { keyField, textField } from "./parts.js";

export function tagOf(item, chosen) {
  if (!item.ready) return "not set up";
  return item.id === chosen ? "in use" : "";
}

function useButton(item, chosen, spec, use) {
  const inUse = item.id === chosen;
  const text = inUse ? "In use" : item.ready ? spec.use : "Not set up";
  const button = make("button", {
    className: `${inUse ? "gold" : "plain"} use`,
    text,
    attrs: { type: "button" },
  });
  button.disabled = inUse || !item.ready;
  button.addEventListener("click", () => !button.disabled && use(item.id));
  return button;
}

export function choiceButton(item, open) {
  const button = make("button", { className: "plain choice", attrs: { type: "button" } }, [
    make("span", { className: "choice-name", text: item.name || item.id }),
    item.model ? make("span", { className: "choice-model", text: item.model }) : null,
    item.shown ? make("span", { className: "choice-key", text: item.shown }) : null,
    make("span", { className: "choice-tag" }),
  ]);
  button.dataset.id = item.id;
  button.classList.toggle("off", !item.ready);
  button.addEventListener("click", () => open(item.id));
  return button;
}

export function resultOf(answer) {
  const data = (answer.ok && answer.data) || {};
  if (data.ok) return `Works (${Number(data.seconds || 0).toFixed(1)} s)`;
  return data.why || answer.error || "It did not answer.";
}

// The editor of the open choice: its fields and what was typed into them that differs from the view.
export function makeEditor(item, chosen, spec, actions) {
  const want = spec.fieldsOf(item);
  const fields = {
    model: want.model ? textField("Model", item.model, "model") : null,
    address: want.address ? textField("Address", item.address, "address") : null,
    key: want.key ? keyField(item.key, item.shown, item.from) : null,
  };
  const saveButton = make("button", { className: "gold save", text: "Save", attrs: { type: "button" } });
  const testButton = make("button", { className: "plain test", text: "Test", attrs: { type: "button" } });
  const line = make("p", { className: "set-line", attrs: { "aria-live": "polite" } });
  const testLine = make("p", { className: "test-line", attrs: { "aria-live": "polite" } });
  saveButton.addEventListener("click", actions.save);
  testButton.addEventListener("click", actions.test);
  const about = spec.about[item.id] || "";
  const node = make("div", { className: "editor" }, [
    make("h3", { text: item.name || item.id }),
    about ? make("p", { className: "set-about", text: about }) : null,
    ...Object.values(fields).map((field) => field && field.node),
    make("div", { className: "set-actions" }, [
      useButton(item, chosen, spec, actions.use),
      testButton,
      saveButton,
    ]),
    line,
    testLine,
  ]);
  function edits() {
    const out = {};
    const model = fields.model ? fields.model.input.value.trim() : "";
    if (model && model !== (item.model || "")) out.model = model;
    const address = fields.address ? fields.address.input.value.trim() : null;
    if (address !== null && address !== (item.address || "")) out.address = address;
    const key = fields.key ? fields.key.typed() : "";
    if (key) out.key = key;
    return out;
  }
  const emptyKey = () => fields.key && fields.key.empty();
  return {
    node,
    edits,
    emptyKey,
    say: (text) => (line.textContent = text),
    told: (t) => (testLine.textContent = t),
  };
}
