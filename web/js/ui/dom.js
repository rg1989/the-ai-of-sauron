// Small DOM helpers shared by the ui modules.
//
//   byId(id) -> element (throws when the page has no such element: a typo is an error, not a silent nothing)
//   make(tag, {className, text, attrs, style}, children[]) -> element
//   clear(node)

export function byId(id) {
  const node = document.getElementById(id);
  if (!node) throw new Error(`The page has no #${id}`);
  return node;
}

export function make(tag, options = {}, children = []) {
  const node = document.createElement(tag);
  if (options.className) node.className = options.className;
  if (options.text !== undefined) node.textContent = options.text;
  for (const [name, value] of Object.entries(options.attrs || {})) node.setAttribute(name, value);
  Object.assign(node.style, options.style || {});
  for (const child of children) if (child) node.append(child);
  return node;
}

export function clear(node) {
  while (node.firstChild) node.firstChild.remove();
}
