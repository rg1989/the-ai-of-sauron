// The level-up card's face (levelup.js shows them in turn): the kicker, the new level, the hero's name, the lines
// of what it gains, and the picks. My own hero's waiting picks (sheet.pending of that level, or any level for the
// sheet's Level up) are asked with the generic picker and sent as the level command; a refusal stays on the card in
// the server's words; "Later" leaves them for the sheet. Another player's hero's card says who chooses.
//
//   paintCard(root, entry, {latest(), meId(), post, close()}) -> asks   asks: the card waits for the picks
//     entry: {hero, level, gains[], picks, picksOnly?}

import { make, clear } from "../dom.js";
import { heroFigure, heroSeat } from "./who.js";
import { makePicker } from "./picker.js";
import { levelBody, startAnswers } from "./picks.js";

function ownerName(state, heroId) {
  const seat = ((state && state.seats) || []).find((s) => s.hero === heroId);
  return seat && seat.owner_name ? seat.owner_name : "Its player";
}

function gainsList(gains) {
  const lines = (gains || []).filter((line) => !/^Level \d+$/.test(line));
  return make(
    "ul",
    { className: "lv-gains" },
    lines.map((line) => make("li", { text: line })),
  );
}

function headOf(entry, name) {
  return [
    make("small", {
      className: "lv-kicker",
      text: entry.picksOnly ? "Choices for the new level" : "Level up!",
    }),
    make("div", { className: "lv-num", text: String(entry.level) }),
    make("h3", { text: name }),
  ];
}

function choices(card, entry, { latest, meId, post, close }) {
  const state = latest();
  const figure = heroFigure(state, entry.hero);
  const pending = figure && figure.sheet.pending;
  const seat = heroSeat(state, entry.hero, meId());
  const wants = entry.picksOnly || entry.picks;
  if (!pending || !wants) return false;
  if (seat === null) {
    const who = ownerName(state, entry.hero);
    card.append(make("p", { className: "lv-who", text: `${who} chooses the new picks on the sheet.` }));
    return false;
  }
  if (!entry.picksOnly && pending.level !== entry.level) {
    card.append(make("p", { className: "lv-who", text: "Choose the new picks on the sheet (Level up)." }));
    return false;
  }
  pickerPart(card, { seat, pending, post, close });
  return true;
}

function pickerPart(card, { seat, pending, post, close }) {
  const box = make("div", { className: "lv-picks" });
  const msg = make("p", { className: "lv-msg", attrs: { role: "status" } });
  const done = make("button", { className: "gold", text: "Choose", attrs: { type: "button" } });
  const later = make("button", { className: "plain", text: "Later", attrs: { type: "button" } });
  let sending = false;
  const picker = makePicker(box, pending.picks, startAnswers(pending.picks), () => paintDone());
  const paintDone = () => (done.disabled = sending || !picker.done());
  paintDone();
  done.addEventListener("click", async () => {
    if (sending || !picker.done()) return;
    sending = true;
    paintDone();
    msg.textContent = "";
    try {
      const answer = await post("level", levelBody(seat, pending.picks, picker.answers()));
      if (answer.ok) close();
      else msg.textContent = answer.error || "";
    } finally {
      sending = false;
      paintDone();
    }
  });
  later.addEventListener("click", close);
  // the refusal sits in the foot beside the buttons: at the end of a long list of picks nobody would see it
  card.append(box, make("div", { className: "lv-buttons" }, [msg, later, done]));
}

export function paintCard(root, entry, deps) {
  clear(root);
  const figure = heroFigure(deps.latest(), entry.hero);
  const name = figure ? figure.name : entry.hero;
  const card = make("div", { className: "lv-card", attrs: { "role": "dialog", "aria-label": "Level up" } });
  card.append(...headOf(entry, name));
  if (!entry.picksOnly) card.append(gainsList(entry.gains));
  const asks = choices(card, entry, deps);
  if (!asks) {
    const go = make("button", { className: "plain lv-go", text: "Continue", attrs: { type: "button" } });
    go.addEventListener("click", deps.close);
    card.append(go);
  }
  root.append(card);
  root.hidden = false;
  return asks;
}
