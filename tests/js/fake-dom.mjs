// A small stand-in for the browser's DOM, enough for the ui modules under test: elements with children, classes,
// dataset, style, attributes, listeners and a few form fields. installDom() puts `document` (with a body) on
// globalThis; every element made is a FakeElement.

class ClassList {
  constructor() {
    this.names = new Set();
  }
  add(...names) {
    names.forEach((n) => this.names.add(n));
  }
  remove(...names) {
    names.forEach((n) => this.names.delete(n));
  }
  contains(name) {
    return this.names.has(name);
  }
  toggle(name, on = !this.names.has(name)) {
    if (on) this.names.add(name);
    else this.names.delete(name);
    return on;
  }
}

export class FakeElement {
  constructor(tag = "div") {
    this.tagName = tag.toUpperCase();
    this.children = [];
    this.parent = null;
    this.classList = new ClassList();
    this.dataset = {};
    this.style = { setProperty: (name, value) => (this.style[name] = value) };
    this.attributes = {};
    this.listeners = {};
    this.hidden = false;
    this.value = "";
    this.placeholder = "";
    this.text = "";
  }
  get className() {
    return [...this.classList.names].join(" ");
  }
  set className(names) {
    this.classList.names = new Set(String(names).split(/\s+/).filter(Boolean));
  }
  get textContent() {
    return this.text + this.children.map((c) => c.textContent).join("");
  }
  set textContent(text) {
    this.children = [];
    this.text = String(text);
  }
  get firstChild() {
    return this.children[0] || null;
  }
  append(...nodes) {
    for (const node of nodes) {
      if (node.parent) node.remove();
      node.parent = this;
      this.children.push(node);
    }
  }
  before(...nodes) {
    for (const node of nodes) {
      if (node.parent) node.remove();
      node.parent = this.parent;
      this.parent.children.splice(this.parent.children.indexOf(this), 0, node);
    }
  }
  remove() {
    if (!this.parent) return;
    this.parent.children = this.parent.children.filter((c) => c !== this);
    this.parent = null;
  }
  setAttribute(name, value) {
    this.attributes[name] = String(value);
  }
  getAttribute(name) {
    return name in this.attributes ? this.attributes[name] : null;
  }
  addEventListener(type, fn) {
    (this.listeners[type] ||= []).push(fn);
  }
  removeEventListener(type, fn) {
    this.listeners[type] = (this.listeners[type] || []).filter((f) => f !== fn);
  }
  dispatch(type, extra = {}) {
    const event = { type, target: this, preventDefault() {}, ...extra };
    for (const fn of this.listeners[type] || []) fn(event);
    return event;
  }
  click() {
    this.dispatch("click");
  }
  focus() {}
  blur() {}
  setSelectionRange() {}
  querySelector(selector) {
    return this.all().find((node) => node.matches(selector)) || null;
  }
  querySelectorAll(selector) {
    return this.all().filter((node) => node.matches(selector));
  }
  matches(selector) {
    if (selector.startsWith("."))
      return selector
        .slice(1)
        .split(".")
        .every((name) => this.classList.contains(name));
    return this.tagName === selector.toUpperCase();
  }
  all() {
    return this.children.flatMap((child) => [child, ...child.all()]);
  }
}

export function installDom() {
  globalThis.document = {
    body: new FakeElement("body"),
    createElement: (tag) => new FakeElement(tag),
    createElementNS: (ns, tag) => new FakeElement(tag), // an SVG element (ui/hero-gauges.js)
  };
  return globalThis.document;
}

export function el(tag = "div", className = "") {
  const node = new FakeElement(tag);
  if (className) node.className = className;
  return node;
}
