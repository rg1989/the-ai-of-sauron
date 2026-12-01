// Settings > Usage, the host's (docs/SPEC.md 5b "Usage"): how much is left on each paid or capped service, read
// from GET /api/usage each time the tab opens and by its Refresh button. One row a service: its name, a bar of the
// share used where there is a limit (low when under a fifth is left), its numbers in plain words (usage-words.js)
// and when it starts again in this screen's own time. Gemini has no balance for an API key: the game's own count,
// with a link to Google's page. The server never sends a key, and this tab never shows one.
//
//   makeUsageTab({pane, get, now?}) -> {show()}      get(path) -> JSON or null; now() -> Date (tests fix it)

import { make, clear } from "../dom.js";
import { lead, note } from "./parts.js";
import { decisionsRow, geminiRow, voiceRow } from "./usage-words.js";

const NOT_READ = "The usage could not be read. Is the game's server running?";
const NOT_KNOWN = { off: "Not known." };
const LOW = 0.2; // a bar is low when less than this share is left

function bar(used, limit) {
  const share = limit > 0 ? Math.min(1, Math.max(0, used / limit)) : 1;
  const fill = make("div", { className: "usage-fill", style: { width: `${Math.round(share * 100)}%` } });
  const attrs = {
    "role": "meter",
    "aria-label": "Used",
    "aria-valuemin": "0",
    "aria-valuemax": String(limit),
    "aria-valuenow": String(Math.round(used)),
  };
  const meter = make("div", { className: "usage-bar", attrs }, [fill]);
  meter.classList.toggle("low", 1 - share < LOW);
  return meter;
}

function link({ href, text }) {
  if (!href) return null;
  return make("a", {
    className: "usage-link",
    text,
    attrs: { href, target: "_blank", rel: "noopener noreferrer" },
  });
}

function rowNode(id, shown) {
  const head = make("div", { className: "usage-head" }, [
    make("span", { className: "usage-name", text: shown.name }),
    make("span", { className: "usage-by", text: shown.by }),
  ]);
  const node = make("div", { className: `usage-row usage-${id}` }, [head]);
  node.classList.toggle("off", Boolean(shown.off));
  if (!shown.off && shown.limit !== undefined) node.append(bar(shown.used, shown.limit));
  shown.words.forEach((line, i) => {
    node.append(make("p", { className: i ? "usage-more" : "usage-words", text: line }));
  });
  if (shown.link) node.append(link(shown.link));
  return node;
}

function rowsOf(view, now) {
  return [
    rowNode("decisions", decisionsRow(view.decisions || NOT_KNOWN, now)),
    rowNode("voice", voiceRow(view.voice || NOT_KNOWN, now)),
    rowNode("gemini", geminiRow(view.gemini || {})),
  ];
}

export function makeUsageTab({ pane, get, now = () => new Date() }) {
  const refresh = make("button", {
    className: "plain usage-refresh",
    text: "Refresh",
    attrs: { type: "button" },
  });
  refresh.addEventListener("click", () => show());
  const actions = make("div", { className: "set-actions" }, [refresh]);

  function paint(view) {
    clear(pane);
    pane.append(lead("How much is left on the paid services. No key is ever shown here."));
    if (view) pane.append(...rowsOf(view, now()));
    else pane.append(lead(NOT_READ));
    pane.append(actions, note("Read fresh from each service; ElevenLabs is asked at most once a minute."));
  }

  async function show() {
    refresh.disabled = true;
    if (!pane.querySelector(".usage-row")) {
      clear(pane);
      pane.append(lead("Reading the usage..."));
    }
    const view = await get("/api/usage");
    refresh.disabled = false;
    paint(view && view.decisions ? view : null);
  }

  return { show };
}
