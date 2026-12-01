// The menu tests' shared setup (menus.test.mjs, menu-keys.test.mjs): a snapshot, the page's menu nodes on the fake
// DOM, makeMenus with recording post, ask, toast and settings, and the title's entries.
import { el } from "./fake-dom.mjs";
import { makeMenus } from "../../web/js/ui/menus.js";

export const CAMPAIGN = {
  id: "runaway-bestiary",
  name: "The Runaway Bestiary",
  tone: "Bright storybook comedy",
  overview: "Every page blew out of the window.",
  cover: "/art/cutscenes/runaway-bestiary/great-sneeze.jpg",
};

export const state = (phase, extra = {}) => ({
  v: 1,
  phase,
  host: "host",
  game: phase === "menu" ? null : "g-1",
  campaign: phase === "menu" ? null : { id: CAMPAIGN.id, name: CAMPAIGN.name },
  campaigns: [CAMPAIGN],
  players: [{ id: "host", name: "Roman", host: true, online: true }],
  ...extra,
});

export let nodes;
export let posted;
export let asked;
export let opened;
export let refreshed;
export let toasts;

function nodeSet() {
  const names = [
    "root",
    "title",
    "titleMenu",
    "stories",
    "storiesBack",
    "storiesKicker",
    "storyCards",
    "saves",
    "savesBack",
    "savesList",
  ];
  names.push("name", "nameBack", "nameForm", "nameInput", "nameNote", "waiting", "waitingLine");
  names.push("waitingSettings");
  return Object.fromEntries(names.map((n) => [n, el(n === "nameInput" ? "input" : "div")]));
}

export function made({
  meId = "host",
  name = "Roman",
  answer = true,
  current = state("menu"),
  entered,
} = {}) {
  nodes = nodeSet();
  posted = [];
  asked = [];
  opened = [];
  refreshed = 0;
  toasts = [];
  const latest = { now: current };
  const kept = { on: false };
  const menus = makeMenus({
    nodes,
    me: { id: meId, name },
    latest: () => latest.now,
    post: async (route, body) => {
      posted.push([route, body]);
      return { ok: true };
    },
    ask: async (text) => {
      asked.push(text);
      return answer;
    },
    toast: (text) => toasts.push(text),
    settings: { open: (tab) => opened.push(tab), isOpen: () => false },
    entered: entered || { get: () => kept.on, set: (on) => (kept.on = on) },
    refresh: () => refreshed++,
  });
  const show = (s, before = latest.now) => {
    latest.now = s;
    menus.latest(s, before);
  };
  show(current, null);
  return { menus, show, kept };
}

export const entries = () => nodes.titleMenu.querySelectorAll(".mm");
export const labels = () => entries().map((b) => b.querySelector("b").textContent);
export const tick = () => new Promise((r) => setTimeout(r, 0));
export const playButton = () => nodes.storyCards.querySelector(".story-card").querySelector("button");
