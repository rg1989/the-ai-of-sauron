// Push to talk: hold the mic button (or hold V when not typing). The browser records audio/webm while it is held;
// on release the clip goes to POST /api/talk?seat=N&ext=webm and the words land in the text box as a draft (the
// player reads them and sends). A clip shorter than 450 ms is dropped with a hint to hold. The mic needs a secure page: localhost and
// guest.localhost both are.
//
//   makeMic({button, seat(), postAudio, onText(text), note(text, calm)}) -> {start(), stop()}

const SHORTEST_MS = 450;
const FORMATS = [
  { mime: "audio/webm", ext: "webm" },
  { mime: "audio/mp4", ext: "mp4" },
  { mime: "audio/ogg", ext: "ogg" },
];

let streamPromise = null;
let streamDevices = null;

function isLive(stream) {
  const tracks = stream && typeof stream.getAudioTracks === "function" ? stream.getAudioTracks() : null;
  if (!tracks || !tracks.length) return true;
  return tracks.every((track) => track.readyState === "live");
}

async function microphone() {
  const devices = navigator.mediaDevices;
  if (streamPromise && streamDevices === devices) {
    try {
      const existing = await streamPromise;
      if (isLive(existing)) return existing;
    } catch {
      // fall through and re-acquire
    }
    streamPromise = null;
  }
  streamDevices = devices;
  streamPromise = devices
    .getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } })
    .catch((error) => {
      streamPromise = null;
      throw error;
    });
  return streamPromise;
}

function chooseFormat() {
  if (typeof MediaRecorder.isTypeSupported !== "function") return FORMATS[0];
  for (const fmt of FORMATS) {
    if (MediaRecorder.isTypeSupported(fmt.mime)) return fmt;
  }
  return { mime: "", ext: "webm" };
}

function startClip(stream, who, onDone) {
  const fmt = chooseFormat();
  const recorder = fmt.mime ? new MediaRecorder(stream, { mimeType: fmt.mime }) : new MediaRecorder(stream);
  const clip = {
    recorder,
    chunks: [],
    startedAt: performance.now(),
    seat: who,
    mime: recorder.mimeType || fmt.mime || "audio/webm",
    ext: fmt.ext,
  };
  recorder.ondataavailable = (event) => event.data.size && clip.chunks.push(event.data);
  recorder.onstop = () => onDone(clip);
  recorder.start();
  return clip;
}

export function makeMic({ button, seat, postAudio, onText, note }) {
  let recording = null; // {recorder, chunks, startedAt, seat, mime, ext}
  let wanted = false;

  async function send(clip) {
    note("Listening…", true);
    const blob = new Blob(clip.chunks, { type: clip.mime || "audio/webm" });
    const answer = await postAudio(clip.seat, blob, clip.ext);
    const text = answer.ok && answer.data ? (answer.data.text || "").trim() : "";
    if (!answer.ok) note(answer.error);
    else if (!text) note("Didn't catch that.", true);
    else {
      note("");
      onText(text);
    }
  }

  function finished(clip) {
    button.classList.remove("rec");
    if (performance.now() - clip.startedAt < SHORTEST_MS)
      return note("Hold the mic (or V) while you speak.", true);
    send(clip);
  }

  async function start() {
    const who = seat();
    if (recording || who === null || wanted) return;
    wanted = true;
    let stream;
    try {
      stream = await microphone();
    } catch {
      wanted = false;
      return note("Microphone blocked: allow it, or type instead.");
    }
    if (!wanted) return; // let go before the microphone opened
    try {
      recording = startClip(stream, who, finished);
    } catch {
      wanted = false;
      recording = null;
      button.classList.remove("rec");
      return note("Microphone recording is not available here: type instead.");
    }
    button.classList.add("rec");
    note("Recording… let go to stop.", true);
  }

  function stop() {
    wanted = false;
    if (!recording) return;
    const clip = recording;
    recording = null;
    clip.recorder.stop();
  }

  button.addEventListener("pointerdown", (event) => {
    event.preventDefault();
    // The pointer stays the button's until it lets go, so the button moving under it never ends the hold.
    button.setPointerCapture?.(event.pointerId);
    start();
  });
  for (const name of ["pointerup", "pointerleave", "pointercancel"]) button.addEventListener(name, stop);
  return { start, stop };
}
