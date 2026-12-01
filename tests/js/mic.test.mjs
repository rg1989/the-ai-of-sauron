// Push to talk: a held clip goes to /api/talk for my seat and its words land as a draft; a clip shorter than
// 450 ms is dropped (nothing is sent). The microphone and MediaRecorder are fakes; the clock is mocked.
import { test, mock, beforeEach, afterEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { makeMic } from "../../web/js/ui/mic.js";
import { postAudio } from "../../web/js/net/api.js";

class FakeRecorder {
  constructor(stream, options) {
    this.options = options;
  }
  start() {}
  stop() {
    this.ondataavailable({ data: { size: 10 } });
    this.onstop();
  }
}

let now = 0;
let sent;
let texts;
let notes;

beforeEach(() => {
  installDom();
  globalThis.MediaRecorder = FakeRecorder;
  globalThis.Blob = class {
    constructor(parts, options) {
      this.parts = parts;
      this.type = options.type;
    }
  };
  Object.defineProperty(globalThis, "navigator", {
    value: { mediaDevices: { getUserMedia: async () => ({ id: "stream" }) } },
    configurable: true,
  });
  mock.method(performance, "now", () => now);
  now = 0;
  sent = [];
  texts = [];
  notes = [];
});

afterEach(() => mock.restoreAll());

function mic() {
  return makeMic({
    button: el("button"),
    seat: () => 2,
    postAudio: async (seat, blob) => {
      sent.push([seat, blob.type]);
      return { ok: true, data: { text: "I hide behind the barrel" } };
    },
    onText: (text) => texts.push(text),
    note: (text) => notes.push(text),
  });
}

const tick = () => new Promise((r) => setTimeout(r, 0));

test("a held clip is sent for my seat as webm and its words land as a draft", async () => {
  const m = mic();
  await m.start();
  now = 1200;
  m.stop();
  await tick();
  assert.deepEqual(sent, [[2, "audio/webm"]]);
  assert.deepEqual(texts, ["I hide behind the barrel"]);
});

test("a clip shorter than 450 ms is dropped, and says to hold the mic (a click alone records nothing)", async () => {
  const m = mic();
  await m.start();
  now = 449;
  m.stop();
  await tick();
  assert.deepEqual(sent, []);
  assert.deepEqual(texts, []);
  assert.match(notes.at(-1), /hold/i);
});

test("a press captures the pointer: the button moving under it does not end the hold", async () => {
  const button = el("button");
  const captured = [];
  button.setPointerCapture = (id) => captured.push(id);
  makeMic({ button, seat: () => 2, postAudio: async () => ({ ok: true }), onText() {}, note() {} });
  button.dispatch("pointerdown", { pointerId: 7 });
  assert.deepEqual(captured, [7]);
});

test("letting go before the microphone opened records nothing", async () => {
  const m = mic();
  const starting = m.start();
  m.stop();
  await starting;
  now = 2000;
  m.stop();
  await tick();
  assert.deepEqual(sent, []);
});

test("Safari/WebKit falls back to audio/mp4 and passes matching ext to postAudio", async () => {
  const created = [];
  class SafariRecorder extends FakeRecorder {
    static isTypeSupported(mime) {
      return mime === "audio/mp4";
    }
    constructor(stream, options) {
      super(stream, options);
      created.push(options);
    }
  }
  globalThis.MediaRecorder = SafariRecorder;
  const exts = [];
  const m = makeMic({
    button: el("button"),
    seat: () => 2,
    postAudio: async (seat, blob, ext) => {
      sent.push([seat, blob.type]);
      exts.push(ext);
      return { ok: true, data: { text: "Hello" } };
    },
    onText: (text) => texts.push(text),
    note: (text) => notes.push(text),
  });
  await m.start();
  now = 1000;
  m.stop();
  await tick();
  assert.deepEqual(created, [{ mimeType: "audio/mp4" }]);
  assert.deepEqual(sent, [[2, "audio/mp4"]]);
  assert.deepEqual(exts, ["mp4"]);
});

test("MediaRecorder constructor or start error resets wanted (no deadlock) and notes an error", async () => {
  let failOnce = true;
  class FlakyRecorder extends FakeRecorder {
    constructor(stream, options) {
      super(stream, options);
      if (failOnce) {
        failOnce = false;
        throw new Error("NotSupportedError");
      }
    }
  }
  globalThis.MediaRecorder = FlakyRecorder;
  const m = mic();
  await m.start();
  assert.ok(notes.some((n) => /not available|type instead/i.test(n)));
  await m.start(); // must not be deadlocked with wanted = true
  now = 1000;
  m.stop();
  await tick();
  assert.equal(sent.length, 1);
});

test("re-acquires microphone stream if cached audio track has ended", async () => {
  let acquired = 0;
  let track = { readyState: "live" };
  Object.defineProperty(globalThis, "navigator", {
    value: {
      mediaDevices: {
        getUserMedia: async () => {
          acquired += 1;
          track = { readyState: "live" };
          return { getAudioTracks: () => [track] };
        },
      },
    },
    configurable: true,
  });
  const m = mic();
  await m.start();
  now = 1000;
  m.stop();
  await tick();
  assert.equal(acquired, 1);
  // live track is reused
  await m.start();
  now = 2000;
  m.stop();
  await tick();
  assert.equal(acquired, 1);
  // ended track forces re-acquisition
  track.readyState = "ended";
  await m.start();
  now = 3000;
  m.stop();
  await tick();
  assert.equal(acquired, 2);
});

test("postAudio sends the matching ext query param and Content-Type header", async () => {
  const calls = [];
  const savedFetch = globalThis.fetch;
  globalThis.fetch = async (url, init) => {
    calls.push([url, init.headers["Content-Type"]]);
    return { ok: true, status: 200, json: async () => ({ ok: true, text: "hi" }) };
  };
  try {
    await postAudio(2, { type: "audio/mp4" }, "mp4");
    assert.deepEqual(calls, [["/api/talk?seat=2&ext=mp4", "audio/mp4"]]);
  } finally {
    globalThis.fetch = savedFetch;
  }
});
