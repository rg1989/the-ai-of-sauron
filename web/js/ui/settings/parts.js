// Small parts the settings tabs share: a labelled row, a row of choice buttons with one chosen, a text field and
// the API key field (a password field that starts empty, with "set" or "not set" beside it).
//
//   row(label, children[]) -> element
//   choiceButtons(items [{value, text}], choose(value), className) -> {node, mark(value)}
//   textField(label, value, name) -> {node, input}            the input has the class "<name>-input"
//   keyField(status) -> {node, input, typed(), empty()}       typed(): the key typed, trimmed ("" when none)
//   lead(text), note(text) -> element

import { make } from "../dom.js";

export function row(label, children = []) {
  return make("div", { className: "set-row" }, [
    make("span", { className: "set-label", text: label }),
    ...children,
  ]);
}

export function choiceButtons(items, choose, className) {
  const node = make("div", { className: "set-buttons", attrs: { role: "group" } });
  const buttons = items.map((item) => {
    const button = make("button", {
      className: `plain ${className}`,
      text: item.text,
      attrs: { "type": "button", "aria-pressed": "false" },
    });
    button.dataset.value = String(item.value);
    button.addEventListener("click", () => choose(item.value));
    node.append(button);
    return [item.value, button];
  });
  function mark(value) {
    for (const [itemValue, button] of buttons) {
      const on = itemValue === value;
      button.classList.toggle("chosen", on);
      button.classList.toggle("gold", on);
      button.classList.toggle("plain", !on);
      button.setAttribute("aria-pressed", on ? "true" : "false");
    }
  }
  return { node, mark };
}

export function textField(label, value, name) {
  const input = make("input", {
    className: `set-input ${name}-input`,
    attrs: { "type": "text", "spellcheck": "false", "autocomplete": "off", "aria-label": label },
  });
  input.value = value || "";
  return { node: row(label, [input]), input };
}

// What stands beside the key field: the key as the server masks it (its first and last characters) with where it
// comes from, "set" from a server that sends no mask, or "not set". The whole key never reaches the page.
export function keyWords(status, shown, from) {
  if (status !== "set") return status;
  if (!shown) return "set";
  if (!from) return shown;
  return `${shown}, ${from === "the environment" ? "from the environment" : from}`;
}

export function keyField(status, mask = "", source = "") {
  const input = make("input", {
    className: "set-input key-input",
    attrs: {
      "type": "password",
      "autocomplete": "new-password",
      "spellcheck": "false",
      "placeholder": "Type a new key",
      "aria-label": "API key",
    },
  });
  input.value = "";
  const shown = make("span", {
    className: `key-status ${status === "set" ? "is-set" : "not-set"}`,
    text: keyWords(status, mask, source),
  });
  return {
    node: row("API key", [input, shown]),
    input,
    typed: () => String(input.value || "").trim(),
    empty: () => (input.value = ""),
  };
}

export function lead(text) {
  return make("p", { className: "set-lead", text });
}

export function note(text) {
  return make("p", { className: "set-note", text });
}
