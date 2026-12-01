// A play page whose script fails to load says so in words and offers Reload; it reloads by itself once (LESSONS R6:
// a script that failed to load left the page blank or on "loading..." for ever). The code is the inline script of
// web/index.html (it must run even when every module fails), run here in a sandbox.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const html = readFileSync(new URL("../../web/index.html", import.meta.url), "utf8");
const code = /<script id="load-fault">([\s\S]*?)<\/script>/.exec(html)?.[1];

function page({ reloadedAt = null } = {}) {
  const fault = { hidden: true, textContent: "", children: [], appendChild: (c) => fault.children.push(c) };
  fault.insertBefore = (c) => fault.children.unshift(c);
  const store = new Map(reloadedAt ? [["board-reloaded", String(reloadedAt)]] : []);
  const seen = { reloads: 0, timers: [], listeners: {} };
  const window = {
    addEventListener: (kind, fn) => (seen.listeners[kind] = fn),
  };
  const sandbox = {
    window,
    document: {
      getElementById: (id) => (id === "fault" ? fault : null),
      createElement: (tag) => ({ tag, textContent: "", className: "" }),
      createTextNode: (text) => ({ text }),
    },
    sessionStorage: { getItem: (k) => store.get(k) ?? null, setItem: (k, v) => store.set(k, v) },
    location: { reload: () => (seen.reloads += 1) },
    setTimeout: (fn, ms) => seen.timers.push({ fn, ms }) - 1,
    clearTimeout: (id) => seen.timers.splice(id, 1, { fn: () => {}, ms: -1 }),
    console: { error: () => {} },
    Date,
  };
  vm.runInNewContext(code, sandbox);
  const run = (wait) => seen.timers.filter((t) => wait(t.ms)).forEach((t) => t.fn());
  return { fault, seen, window, store, run };
}

const scriptFailed = { target: { tagName: "SCRIPT", src: "http://localhost:8800/js/main.js" } };

test("the page has the inline load-fault script before its module", () => {
  assert.ok(code, 'no <script id="load-fault"> in web/index.html');
  assert.ok(html.indexOf('id="load-fault"') < html.indexOf('type="module"'));
});

test("a module that fails to load is said in words, with Reload, and the page reloads itself once", () => {
  const p = page();
  p.seen.listeners.error(scriptFailed);
  assert.equal(p.fault.hidden, false);
  assert.match(p.fault.textContent, /did not load/);
  assert.ok(p.fault.children.some((c) => c.textContent === "Reload"));
  p.run((ms) => ms < 10000);
  assert.equal(p.seen.reloads, 1);
  assert.ok(Number(p.store.get("board-reloaded")) > 0);
});

test("after a recent reload (by this page or the board watchdog) it only offers Reload", () => {
  const p = page({ reloadedAt: Date.now() - 1000 });
  p.seen.listeners.error(scriptFailed);
  assert.equal(p.fault.hidden, false);
  p.run((ms) => ms < 10000);
  assert.equal(p.seen.reloads, 0);
});

test("a page that never finished loading says so; a loaded page says nothing", () => {
  const stuck = page();
  stuck.run((ms) => ms >= 10000);
  assert.equal(stuck.fault.hidden, false);
  const fine = page();
  fine.window.dmLoaded = true;
  fine.seen.listeners.error(scriptFailed);
  fine.run(() => true);
  assert.equal(fine.fault.hidden, true);
  assert.equal(fine.seen.reloads, 0);
});

// join review: a stylesheet (the Google Fonts link) that failed offline was told as "The game did not load" and the
// working page reloaded itself. Only a script that did not load, or an uncaught error before main.js ran, counts.
test("a stylesheet or an image that fails to load is not a page that failed", () => {
  const p = page();
  p.seen.listeners.error({ target: { tagName: "LINK", href: "https://fonts.googleapis.com/css2" } });
  p.seen.listeners.error({ target: { tagName: "IMG", src: "/art/x.png" } });
  p.run((ms) => ms < 10000);
  assert.equal(p.fault.hidden, true);
  assert.equal(p.seen.reloads, 0);
});

test("an uncaught error before main.js ran is told; once main.js runs the box goes and no reload comes", () => {
  const p = page();
  p.seen.listeners.error({ target: p.window, message: "Uncaught TypeError: x is undefined" });
  assert.equal(p.fault.hidden, false);
  p.window.dmLoad();
  assert.equal(p.window.dmLoaded, true);
  assert.equal(p.fault.hidden, true);
  p.run(() => true);
  assert.equal(p.seen.reloads, 0);
  assert.equal(p.fault.hidden, true);
});
