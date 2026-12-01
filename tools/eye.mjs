// A muted headless screen: Chrome with its own profile, no sound, driven over the DevTools port.
// It never uses the owner's Chrome profile and never captures the main display: only the page's own pixels.
//
//   node tools/eye.mjs start [port] [url]     start a headless Chrome on a DevTools port (default 9340)
//   node tools/eye.mjs go <url> [port]        load a page in its first tab
//   node tools/eye.mjs shot <file.png> [port] [width] [height]   a screenshot of the page
//   node tools/eye.mjs eval "<js>" [port]     run JavaScript in the page, print the result as JSON
//   node tools/eye.mjs logs [port]            print the console messages seen since start (errors first)
//   node tools/eye.mjs stop [port]            close that Chrome
//
// Where the Chrome runs (tools/eye-place.mjs): on this Mac, or, when recordings/eye-remote.json names a host, on
// that machine over SSH. A remote Chrome reaches the servers of this Mac (localhost:<port>) through the SSH
// connection, so pages, commands and screenshots work the same either way.
// At most `most` screens run at once, and a screen with no command for IDLE seconds is closed by its own watchdog.
// A closed screen is started again with "start".

import { spawn } from "node:child_process";
import { mkdirSync, statSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { place } from "./eye-place.mjs";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const IDLE = 180; // seconds without a command before a screen closes itself
const FLAGS = [
  "--headless=new",
  "--mute-audio",
  "--no-first-run",
  "--autoplay-policy=no-user-gesture-required",
  "--use-fake-ui-for-media-stream",
  "--use-fake-device-for-media-stream",
  "--ignore-gpu-blocklist",
  "--window-size=1600,1000",
];

const stampOf = (port) => join(ROOT, "recordings", `chrome-eye-${port}`, ".last-command");

function touch(port) {
  mkdirSync(dirname(stampOf(port)), { recursive: true });
  writeFileSync(stampOf(port), String(Date.now()));
}

async function start(port, url) {
  const where = place(ROOT);
  if (where.running() >= where.most) {
    console.error(`${where.most} headless screens already run on ${where.name}.`);
    console.error(
      "Wait a few minutes and try again (an idle screen closes itself), and stop yours when you are done.",
    );
    process.exit(1);
  }
  touch(port);
  where.reach(port, url);
  where.launch(port, [...FLAGS, `--remote-debugging-port=${port}`, url || "about:blank"]);
  const me = fileURLToPath(import.meta.url);
  spawn(process.execPath, [me, "watch", String(port)], { detached: true, stdio: "ignore" }).unref();
  await waitUp(port, where.name);
}

// Wait until the DevTools port answers (Chrome takes a few seconds to start).
async function waitUp(port, name) {
  for (let i = 0; i < 80; i++) {
    try {
      await fetch(`http://127.0.0.1:${port}/json/version`);
      console.log(`headless Chrome on DevTools port ${port} (${name})`);
      return;
    } catch {
      await new Promise((resolve) => setTimeout(resolve, 250));
    }
  }
  throw new Error(`Chrome did not answer on port ${port}`);
}

// The watchdog of one screen: closes it after IDLE seconds without a command, and ends when the screen is gone.
async function watch(port) {
  for (;;) {
    await new Promise((resolve) => setTimeout(resolve, 15000));
    let idle = 0;
    try {
      idle = (Date.now() - statSync(stampOf(port)).mtimeMs) / 1000;
      await fetch(`http://127.0.0.1:${port}/json/version`);
    } catch {
      return; // the screen is gone
    }
    if (idle < IDLE) continue;
    try {
      const { ws, send } = await connect(port);
      await send("Browser.close");
      ws.close();
    } catch {
      // already closing
    }
    return;
  }
}

async function connect(port) {
  let list;
  try {
    list = await (await fetch(`http://127.0.0.1:${port}/json`)).json();
  } catch {
    console.error(
      `No headless screen on port ${port}: it was stopped, or closed itself after ${IDLE} idle seconds.`,
    );
    console.error(`Start it again: node tools/eye.mjs start ${port}, then "go" to your page.`);
    process.exit(1);
  }
  const tab = list.find((t) => t.type === "page");
  const ws = new WebSocket(tab.webSocketDebuggerUrl);
  await new Promise((resolve) => (ws.onopen = resolve));
  let id = 0;
  const pending = new Map();
  ws.onmessage = (m) => {
    const d = JSON.parse(m.data);
    if (d.id && pending.has(d.id)) pending.get(d.id)(d);
  };
  const send = (method, params = {}) =>
    new Promise((resolve) => {
      pending.set(++id, resolve);
      ws.send(JSON.stringify({ id, method, params }));
    });
  return { ws, send };
}

async function evaluate(send, expression) {
  const r = await send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
  return r.result?.result?.value ?? r.result?.exceptionDetails ?? r.result;
}

const LOG_HOOK = `(() => { if (window.__eyeLog) return 1; window.__eyeLog = [];
  for (const k of ["log", "warn", "error"]) { const f = console[k].bind(console);
    console[k] = (...a) => { window.__eyeLog.push(k + ": " + a.map(String).join(" ")); f(...a); }; }
  addEventListener("error", (e) => window.__eyeLog.push("error: " + e.message + " at " + e.filename + ":" + e.lineno));
  addEventListener("unhandledrejection", (e) => window.__eyeLog.push("error: unhandled " + e.reason));
  return 1; })()`;

// The page has laid out and drawn at its new size (two frames, then a moment for what follows a resize); gives up
// after 1.5 s so a page that draws nothing is still shot.
const DRAWN = `new Promise((done) => { setTimeout(() => done(0), 1500);
  requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(() => done(1), 150))); })`;

async function shot(send, file, width, height) {
  await send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: false });
  await evaluate(send, DRAWN); // else the HTML over the canvas is still where the old size put it (LESSONS R31)
  const picture = await send("Page.captureScreenshot", { format: "png" });
  mkdirSync(dirname(file), { recursive: true });
  writeFileSync(file, Buffer.from(picture.result.data, "base64"));
  console.log(file);
}

async function page(send, cmd, args, port) {
  if (cmd === "go") {
    place(ROOT).reach(port, args[0]);
    await send("Page.enable");
    await send("Page.addScriptToEvaluateOnNewDocument", { source: LOG_HOOK });
    await send("Page.navigate", { url: args[0] });
  } else if (cmd === "shot") {
    await shot(send, args[0], Number(args[2] || 1600), Number(args[3] || 1000));
  } else if (cmd === "eval") {
    console.log(JSON.stringify(await evaluate(send, args[0]), null, 1));
  } else if (cmd === "logs") {
    console.log(JSON.stringify(await evaluate(send, "window.__eyeLog || []"), null, 1));
  } else if (cmd === "stop") {
    await send("Browser.close");
  }
}

async function main([cmd, ...args]) {
  if (cmd === "start") return start(Number(args[0] || 9340), args[1]);
  if (cmd === "watch") return watch(Number(args[0]));
  const second = cmd === "go" || cmd === "eval" || cmd === "shot";
  const port = Number((second ? args[1] : args[0]) || 9340);
  const { ws, send } = await connect(port);
  touch(port);
  await page(send, cmd, args, port);
  ws.close();
}

main(process.argv.slice(2));
