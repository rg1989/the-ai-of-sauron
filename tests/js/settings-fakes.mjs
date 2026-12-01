// Fakes for the settings tests: a localStorage, a key event, a target that keeps its listeners, the page's voice
// player, and a server that answers GET /api/settings, POST /api/settings and POST /api/settings_test from a
// script (docs/SPEC.md 5b, "The seams between the parts"), and the settings panel made on all of them. No test
// here calls a network.

import { makeSettings } from "../../web/js/ui/settings/index.js";
import { el } from "./fake-dom.mjs";

export function fakeStorage(start = {}) {
  const data = new Map(Object.entries(start));
  return {
    data,
    getItem: (name) => (data.has(name) ? data.get(name) : null),
    setItem: (name, value) => data.set(name, String(value)),
    removeItem: (name) => data.delete(name),
  };
}

export function useStorage(storage) {
  Object.defineProperty(globalThis, "localStorage", { value: storage, configurable: true, writable: true });
  return storage;
}

export function keyEvent(key, extra = {}) {
  return {
    key,
    code: "",
    repeat: false,
    ctrlKey: false,
    metaKey: false,
    altKey: false,
    shiftKey: false,
    target: null,
    prevented: false,
    stopped: false,
    preventDefault() {
      this.prevented = true;
    },
    stopImmediatePropagation() {
      this.stopped = true;
    },
    stopPropagation() {},
    ...extra,
  };
}

export function fakeTarget() {
  const listeners = {};
  return {
    listeners,
    addEventListener(type, fn) {
      (listeners[type] ||= []).push(fn);
    },
    removeEventListener(type, fn) {
      listeners[type] = (listeners[type] || []).filter((f) => f !== fn);
    },
    fire(type, event) {
      for (const fn of [...(listeners[type] || [])]) {
        if (event.stopped) break;
        fn(event);
      }
      return event;
    },
  };
}

export function fakeVoice({ muted = false, volume = 1, speed = 1 } = {}) {
  const calls = [];
  const state = { muted, volume, speed };
  return {
    calls,
    state,
    muted: () => state.muted,
    volume: () => state.volume,
    speed: () => state.speed,
    setMuted(on) {
      state.muted = on;
      calls.push(["muted", on]);
    },
    setVolume(v) {
      state.volume = v;
      calls.push(["volume", v]);
    },
    setSpeed(n) {
      state.speed = n;
      calls.push(["speed", n]);
    },
    unlock() {
      calls.push(["unlock"]);
    },
  };
}

export function hostView() {
  return {
    host: true,
    brain: {
      chosen: "glm",
      providers: [
        { id: "glm", name: "GLM (Z.AI)", model: "glm-4.6", address: null, key: "set", ready: true },
        {
          id: "claude",
          name: "Claude (Anthropic)",
          model: "claude-x",
          address: null,
          key: "not set",
          ready: false,
        },
        { id: "openai", name: "OpenAI", model: "gpt-x", address: null, key: "set", ready: true },
        {
          id: "custom",
          name: "Custom",
          model: "llama",
          address: "http://localhost:11434/v1",
          key: "not set",
          ready: true,
        },
      ],
    },
    voice: {
      chosen: "kokoro",
      engines: [
        { id: "kokoro", name: "Kokoro", key: null, ready: true },
        { id: "elevenlabs", name: "ElevenLabs", key: "not set", ready: false },
        { id: "off", name: "Off", key: null, ready: true },
      ],
    },
  };
}

// The server: get(path) answers the view; post(kind, body) keeps every command and answers what `answers` says
// (a function of kind and body), by default the view again.
export function fakeServer({ view = hostView(), answers = null } = {}) {
  const posts = [];
  const gets = [];
  return {
    posts,
    gets,
    view,
    async get(path) {
      gets.push(path);
      return structuredClone(view);
    },
    async post(kind, body) {
      posts.push([kind, structuredClone(body)]);
      if (answers) return answers(kind, body);
      return { ok: true, status: 200, data: structuredClone(view), error: null };
    },
  };
}

export const flush = async () => {
  for (let i = 0; i < 10; i++) await Promise.resolve();
};

export const LEVELS = [
  { id: "story", name: "Story", about: "Foes are easy to hit and seldom hit you." },
  { id: "easy", name: "Easy", about: "Foes are a little easier than written." },
];
export const snapshot = { phase: "lobby", host: "host", difficulty: { level: "story", levels: LEVELS } };

export function panel({
  host = true,
  server = fakeServer(),
  voice = fakeVoice(),
  music = null,
  onChange,
} = {}) {
  const root = el("div");
  root.hidden = true;
  const target = fakeTarget();
  const toasts = [];
  let hostNow = host;
  const settings = makeSettings({
    root,
    post: server.post,
    get: server.get,
    latest: () => snapshot,
    isHost: () => hostNow,
    voice,
    music,
    toast: (text, options) => toasts.push([text, options]),
    target,
    onChange,
  });
  const setHost = (on) => (hostNow = on);
  return { root, target, toasts, settings, server, voice, setHost };
}

export const tabsShown = (root) =>
  root
    .querySelectorAll(".tab")
    .filter((b) => !b.hidden)
    .map((b) => b.textContent);
export const paneOn = (root) => root.querySelectorAll(".pane").find((p) => !p.hidden);
export const buttonNamed = (root, text) =>
  root.querySelectorAll("button").find((b) => b.textContent.startsWith(text)) || null;
