// The pause wired to the page (web/js/play/page-pause.js, docs/SPEC.md 5b): in play the game menu or the settings
// opened from it hold the screen, closing the last releases it; outside play they hold nothing; another player's
// pause shows the paused mark, with "Resume for everyone" for the host; the host's resume closes a guest's menu.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { makePagePause } from "../../web/js/play/page-pause.js";
import { fakeClock, flush } from "./fake-clock.mjs";

function panelLike() {
  let open = false;
  return { isOpen: () => open, open: () => (open = true), close: () => (open = false) };
}

function setup({ host = false, view = "play" } = {}) {
  const { clock } = fakeClock();
  const root = el();
  const sent = [];
  let v = 10;
  const page = makePagePause({
    post: async (kind, body) => {
      sent.push(body);
      v += 1;
      return { ok: true, data: { ok: true, v } };
    },
    me: { id: "me", name: "Nina" },
    isHost: () => host,
    root,
    clock,
  });
  const gameMenu = panelLike();
  const settings = panelLike();
  const where = { view };
  page.take({ phase: view === "lobby" ? "lobby" : "play", v: 10, paused: null });
  page.attach({ view: () => where.view, gameMenu, settings });
  return { page, clock, root, sent, gameMenu, settings, where, v: () => v };
}

beforeEach(() => installDom());

test("the menu, then the settings opened from it, hold the screen; closing the last releases it", async () => {
  const { page, clock, gameMenu, settings, sent } = setup();
  gameMenu.open();
  page.changed();
  assert.equal(clock.held(), true);
  settings.open();
  gameMenu.close();
  page.changed();
  assert.equal(clock.held(), true);
  settings.close();
  page.changed();
  assert.equal(clock.held(), false);
  await page.whenSent();
  assert.deepEqual(sent, [{ on: true }, { on: false }]);
});

test("in a lobby the game menu holds nothing", async () => {
  const { page, clock, gameMenu, sent } = setup({ view: "lobby" });
  gameMenu.open();
  page.changed();
  await flush();
  assert.equal(clock.held(), false);
  assert.deepEqual(sent, []);
});

test("another player's pause shows the mark; the host's has Resume for everyone", async () => {
  const guest = setup();
  guest.page.take({ phase: "play", v: 11, paused: { by: ["Roman"] } });
  assert.equal(guest.root.hidden, false);
  assert.match(guest.root.textContent, /Paused: Roman opened the menu/);
  assert.equal(guest.root.querySelectorAll("button").length, 0);
  const host = setup({ host: true });
  host.page.take({ phase: "play", v: 11, paused: { by: ["Nina"] } });
  const resume = host.root.querySelectorAll("button")[0];
  assert.equal(resume.textContent, "Resume for everyone");
  resume.click();
  await host.page.whenSent();
  assert.deepEqual(host.sent.at(-1), { on: false, all: true });
  host.page.take({ phase: "play", v: 12, paused: null });
  assert.equal(host.root.hidden, true);
  assert.equal(host.clock.held(), false);
});

test("the host's resume for everyone closes this screen's menu and settings", async () => {
  const { page, clock, gameMenu, settings, v } = setup();
  settings.open();
  page.changed();
  await page.whenSent();
  page.take({ phase: "play", v: v() + 1, paused: null });
  assert.equal(gameMenu.isOpen(), false);
  assert.equal(settings.isOpen(), false);
  assert.equal(clock.held(), false);
});

test("the host who left for the title keeps the game paused; Continue lets it go on", async () => {
  const { page, clock, gameMenu, where, sent } = setup({ host: true });
  gameMenu.open();
  page.changed();
  where.view = "title"; // Leave game: the tab is at the title before the menu closes
  gameMenu.close();
  page.changed();
  assert.equal(clock.held(), true);
  where.view = "play"; // Continue
  page.changed();
  assert.equal(clock.held(), false);
  await page.whenSent();
  assert.deepEqual(sent, [{ on: true }, { on: false }]);
});

test("the host at the title of a lobby, and a guest who waits, pause nothing", async () => {
  const host = setup({ host: true, view: "lobby" });
  host.where.view = "title";
  host.page.changed();
  const guest = setup();
  guest.where.view = "waiting";
  guest.page.changed();
  await flush();
  assert.equal(host.clock.held(), false);
  assert.equal(guest.clock.held(), false);
  assert.deepEqual([...host.sent, ...guest.sent], []);
});
