// The rest on the character sheet (docs/heroes.md sections 5 and 6), at its top: outside a rest the hero's own
// player may ask for a short or a long rest here (as in the game menu); while the party rests the sheet says so,
// and during a short rest it has "Spend a Hit Die", during a long rest a caster's prepared-spell picker (a bard's
// sheet says why it has none; an unfinished choice survives new snapshots until the rest ends). In a fight
// there is no rest. Another player's hero shows only that the party rests. The server judges every request.
//
//   restPart(state, figure, {controls, ask(route, body)}) -> <section> | null
//     ask: posts the command for this hero's seat (hero-window.js), a refusal shows in the window's line

import { make } from "../dom.js";
import { makePicker } from "./picker.js";
import { startAnswers } from "./picks.js";
import { REST_KINDS, hitDieLine, preparePick, prepareWords, restNote } from "./rest.js";

// An unfinished prepared-spell choice, per hero, kept while the long rest lasts: the sheet is drawn again for every
// new snapshot of the hero, and that must not undo the player's clicks. A new rest starts from the hero's list.
const drafts = new Map();

function askRest(ask) {
  const buttons = REST_KINDS.map((one) => {
    const button = make("button", {
      className: "plain sh-restbtn",
      text: one.label,
      attrs: { type: "button", title: one.sub },
    });
    button.addEventListener("click", () => ask("rest", { kind: one.kind }));
    return button;
  });
  return make("section", { className: "sh-rest" }, [
    make("h4", { text: "Rest" }),
    make("div", { className: "sh-restrow" }, [
      ...buttons,
      make("small", { text: "Short: an hour, Hit Dice heal. Long: eight hours, everything back." }),
    ]),
  ]);
}

function hitDiePart(sheet, ask) {
  const line = hitDieLine(sheet);
  const button = make("button", { className: "gold sh-hitdie", text: line.label, attrs: { type: "button" } });
  button.disabled = !line.can;
  button.addEventListener("click", () => ask("hit_die", {}));
  return make("div", { className: "sh-restrow" }, [button, make("small", { text: line.left })]);
}

function preparePart(hero, sheet, ask) {
  const pick = preparePick(sheet.spellcasting);
  const why = prepareWords(sheet.spellcasting);
  if (why) return make("small", { className: "sh-prepare-why", text: why });
  if (!pick) return null;
  const box = make("div", { className: "sh-prepare" });
  const send = make("button", { className: "gold", text: "Prepare these", attrs: { type: "button" } });
  const start = drafts.get(hero) || startAnswers([pick]);
  const picker = makePicker(box, [pick], start, (answers) => {
    drafts.set(hero, answers);
    paint();
  });
  const paint = () => (send.disabled = !picker.done());
  paint();
  send.addEventListener("click", () => ask("prepare", { spells: picker.answers().prepare }));
  return make("div", {}, [box, make("div", { className: "sh-restrow" }, [send])]);
}

export function restPart(state, figure, { controls, ask }) {
  if (!state || state.fight) return null;
  const note = restNote(state);
  if (!note || note.kind !== "long") drafts.clear();
  if (!note) return controls ? askRest(ask) : null;
  const parts = [make("h4", { text: note.title })];
  if (controls && note.kind === "short") parts.push(hitDiePart(figure.sheet, ask));
  if (controls && note.kind === "long") parts.push(preparePart(figure.id, figure.sheet, ask));
  const box = make("section", { className: "sh-rest resting" }, parts);
  box.dataset.rest = note.kind;
  return box;
}
