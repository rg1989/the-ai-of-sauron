// Settings > Usage (web/js/ui/settings/usage.js, docs/SPEC.md 5b "Usage"): the host's tab of what is left on each
// paid or capped service, from GET /api/usage, each time it opens and by Refresh: a row a service with its numbers
// in plain words, a bar where there is a limit, the reset time in this screen's own time, Gemini's spend counted by
// the game with Google's page. A guest never has the tab and never asks for it. Never "null", "undefined", "NaN".
process.env.TZ = "America/New_York"; // the screen's own time: 00:00 UTC is 19:00 the day before here

import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";

import { installDom } from "./fake-dom.mjs";
import { makeUsageTab } from "../../web/js/ui/settings/usage.js";
import { whenLocal, money } from "../../web/js/ui/settings/usage-words.js";
import {
  buttonNamed,
  fakeServer,
  fakeStorage,
  flush,
  panel,
  paneOn,
  tabsShown,
  useStorage,
} from "./settings-fakes.mjs";

const NOW = new Date("2026-11-18T15:00:00Z"); // 10:00 in New York

function usage(more = {}) {
  return {
    decisions: { used: 1234.5, cap: 9000, free: 10000, unit: "neurons", resets: "2026-11-19T00:00:00Z" },
    voice: {
      used: 61800,
      limit: 100000,
      unit: "characters",
      resets: "2026-11-30T00:53:20Z",
      plan: "creator",
    },
    gemini: {
      today: 0,
      month: 0.0042,
      unit: "USD",
      counted: true,
      calls: 3,
      link: "https://aistudio.google.com/usage",
    },
    ...more,
  };
}

function tab(answers) {
  const pane = document.createElement("section");
  const gets = [];
  const queue = [...answers];
  const get = async (path) => {
    gets.push(path);
    return queue.length > 1 ? queue.shift() : queue[0];
  };
  return { pane, gets, usageTab: makeUsageTab({ pane, get, now: () => NOW }) };
}

const rowOf = (pane, name) => pane.querySelector(`.usage-${name}`);
const fillOf = (row) => row.querySelector(".usage-fill");

beforeEach(() => {
  installDom();
  useStorage(fakeStorage());
});

test("three rows: the decisions, the voices and Gemini, read when the tab shows", async () => {
  const { pane, gets, usageTab } = tab([usage()]);
  await usageTab.show();
  assert.deepEqual(gets, ["/api/usage"]);
  const text = pane.textContent;
  assert.match(rowOf(pane, "decisions").textContent, /7,766 of 9,000 neurons left today/);
  assert.match(rowOf(pane, "decisions").textContent, /free allowance is 10,000/);
  assert.match(rowOf(pane, "voice").textContent, /38,200 of 100,000 characters left/);
  assert.match(rowOf(pane, "voice").textContent, /Creator plan/);
  assert.match(rowOf(pane, "gemini").textContent, /\$0\.00 today/);
  assert.match(rowOf(pane, "gemini").textContent, /under \$0\.01 this month/);
  assert.match(rowOf(pane, "gemini").textContent, /counted by the game/i);
  assert.doesNotMatch(text, /null|undefined|NaN/);
});

test("a bar shows the share used where there is a limit; Gemini has no bar", async () => {
  const { pane, usageTab } = tab([usage()]);
  await usageTab.show();
  assert.equal(fillOf(rowOf(pane, "decisions")).style.width, "14%");
  assert.equal(fillOf(rowOf(pane, "voice")).style.width, "62%");
  assert.equal(rowOf(pane, "gemini").querySelector(".usage-bar"), null);
  const meter = rowOf(pane, "voice").querySelector(".usage-bar");
  assert.equal(meter.attributes["role"], "meter");
  assert.equal(meter.attributes["aria-valuenow"], "61800");
});

test("little left marks the bar low", async () => {
  const nearly = usage({ voice: { ...usage().voice, used: 95000 } });
  const { pane, usageTab } = tab([nearly]);
  await usageTab.show();
  assert.ok(rowOf(pane, "voice").querySelector(".usage-bar").classList.contains("low"));
  assert.ok(!rowOf(pane, "decisions").querySelector(".usage-bar").classList.contains("low"));
});

test("the reset times are in this screen's own time", async () => {
  const { pane, usageTab } = tab([usage()]);
  await usageTab.show();
  assert.match(rowOf(pane, "decisions").textContent, /Starts again today at 19:00 \(00:00 UTC\)/);
  assert.match(rowOf(pane, "voice").textContent, /Starts again on 29 November at 19:53/);
  assert.equal(whenLocal("2026-11-19T15:00:00Z", NOW), "tomorrow at 10:00");
});

test("a service that is off says why in words, with no bar", async () => {
  const off = usage({
    voice: { off: "No ElevenLabs key is set." },
    decisions: { off: "No Cloudflare keys are set." },
  });
  const { pane, usageTab } = tab([off]);
  await usageTab.show();
  assert.match(rowOf(pane, "voice").textContent, /No ElevenLabs key is set\./);
  assert.equal(rowOf(pane, "voice").querySelector(".usage-bar"), null);
  assert.ok(rowOf(pane, "voice").classList.contains("off"));
  assert.match(rowOf(pane, "decisions").textContent, /No Cloudflare keys are set\./);
  assert.doesNotMatch(pane.textContent, /null|undefined|NaN/);
});

test("the decisions cap reached reads plainly", async () => {
  const spent = usage({ decisions: { ...usage().decisions, used: 9000.4 } });
  const { pane, usageTab } = tab([spent]);
  await usageTab.show();
  assert.match(rowOf(pane, "decisions").textContent, /None left today/);
  assert.equal(fillOf(rowOf(pane, "decisions")).style.width, "100%");
});

test("Gemini links to Google's own usage page, in a new tab", async () => {
  const { pane, usageTab } = tab([usage()]);
  await usageTab.show();
  const link = rowOf(pane, "gemini").querySelector("a");
  assert.equal(link.attributes.href, "https://aistudio.google.com/usage");
  assert.equal(link.attributes.target, "_blank");
  assert.match(link.attributes.rel, /noopener/);
  assert.match(rowOf(pane, "gemini").textContent, /3 calls this month/);
});

test("Refresh reads again and shows the new numbers", async () => {
  const later = usage({ decisions: { ...usage().decisions, used: 4500 } });
  const { pane, gets, usageTab } = tab([usage(), later]);
  await usageTab.show();
  buttonNamed(pane, "Refresh").click();
  await flush();
  assert.equal(gets.length, 2);
  assert.match(rowOf(pane, "decisions").textContent, /4,500 of 9,000 neurons left today/);
});

test("no answer says the usage could not be read, and Refresh stays", async () => {
  const { pane, usageTab } = tab([null]);
  await usageTab.show();
  assert.match(pane.textContent, /could not be read/);
  assert.ok(buttonNamed(pane, "Refresh"));
});

test("money: cents, and under a cent says so", () => {
  assert.equal(money(0), "$0.00");
  assert.equal(money(0.004), "under $0.01");
  assert.equal(money(1.236), "$1.24");
});

test("the host has a Usage tab between Voices and Keys; a guest has none and never asks", async () => {
  const server = fakeServer();
  const host = panel({ server });
  host.settings.open("usage");
  await flush();
  assert.deepEqual(tabsShown(host.root), ["Sound", "Game", "DM", "Voices", "Usage", "Keys"]);
  assert.ok(paneOn(host.root).classList.contains("pane-usage"));
  assert.deepEqual(server.gets, ["/api/usage"]);
  const guestServer = fakeServer();
  const guest = panel({ host: false, server: guestServer });
  guest.settings.open("usage");
  await flush();
  assert.deepEqual(tabsShown(guest.root), ["Sound", "Game", "Keys"]);
  assert.ok(paneOn(guest.root).classList.contains("pane-sound"));
  assert.deepEqual(guestServer.gets, []);
});
