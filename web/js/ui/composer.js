// The composer: what my hero says or does. A text box (Enter sends, Shift+Enter a new line), Send, and a hero
// picker only when I play more than one seat. The floor is the server's: while it is closed the box shows why as
// its placeholder and still lets me type; a refusal (409 with a reason) keeps the draft and shows the reason above
// the box. Spoken words land here as a draft (ui/mic.js) and are sent like typed ones.
//
//   makeComposer({form, draft, picker, note, meId(), post, onSeat()?}) ->
//     {render(latest), seat(), addDraft(text), startWords(text), say(text), boxEmpty(), note(text, calm)}
//   startWords("Maple, "): the words to someone a click picked start the box (what was typed is kept after them)
//   onSeat(): told when the picker chose another hero (the action panel shows that hero: ui/panel-view.js)

import { make, clear } from "./dom.js";
import { mySeats, pickSeat } from "./seats.js";

const OPEN_HINT = "What do you do?";

function heroName(state, seat) {
  const figure = (state.figures || []).find((f) => f.id === seat.hero);
  return figure ? figure.name : seat.hero;
}

function fillPicker(picker, state, seats, selected) {
  const want = seats.map((s) => `${s.id}:${heroName(state, s)}`).join("|");
  if (picker.dataset.seats !== want) {
    clear(picker);
    for (const seat of seats) {
      picker.append(make("option", { text: heroName(state, seat), attrs: { value: String(seat.id) } }));
    }
    picker.dataset.seats = want;
  }
  picker.value = String(selected);
  picker.hidden = seats.length < 2;
}

const STILL_PLAYING = "The answer is still playing.";

function placeholderFor(state, seats, me) {
  if (!seats.length) return "You are watching.";
  const floor = state.floor || { open: true };
  if (floor.open) return OPEN_HINT;
  if (floor.busy === "screens" && (floor.waiting || []).includes(me)) return STILL_PLAYING;
  return floor.why || "Wait a moment.";
}

function wireBox({ form, draft, picker }, on) {
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    on.send();
  });
  draft.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
      event.preventDefault();
      on.send();
    }
    if (event.key === "Escape") draft.blur();
  });
  draft.addEventListener("input", on.typed);
  picker.addEventListener("change", on.picked);
}

function focusEnd(draft) {
  draft.focus();
  draft.setSelectionRange(draft.value.length, draft.value.length);
}

function startWords(draft, text) {
  const rest = draft.value.trim();
  if (!rest.startsWith(text.trim())) draft.value = `${text}${rest}`;
  focusEnd(draft);
}

function addDraft(draft, text) {
  const before = draft.value.trim();
  draft.value = before ? `${before} ${text}` : text;
  focusEnd(draft);
}

export function makeComposer({ form, draft, picker, note, meId, post, onSeat = () => {} }) {
  let latest = null;
  let chosen = null;
  let selected = null;
  let sending = false;

  function showNote(text, calm = false) {
    note.textContent = text || "";
    note.classList.toggle("calm", calm);
  }

  function render(state) {
    latest = state;
    const seats = mySeats(state, meId());
    selected = pickSeat(state, meId(), chosen);
    fillPicker(picker, state, seats, selected);
    draft.placeholder = placeholderFor(state, seats, meId());
    draft.classList.toggle("closed", Boolean(state.floor && !state.floor.open));
    document.body.classList.toggle("watching", !seats.length);
  }

  async function say(text) {
    const words = text.trim();
    if (!words || sending || selected === null) return;
    sending = true;
    const answer = await post("say", { seat: selected, text: words });
    sending = false;
    if (answer.ok) {
      if (draft.value.trim() === words) draft.value = "";
      showNote("");
    } else {
      draft.value = draft.value || words;
      showNote(answer.error);
    }
  }

  wireBox(
    { form, draft, picker },
    {
      send: () => say(draft.value),
      typed: () => showNote(""),
      picked: () => {
        chosen = Number(picker.value);
        if (latest) render(latest);
        onSeat();
      },
    },
  );

  return {
    render,
    seat: () => selected,
    say,
    note: showNote,
    boxEmpty: () => !draft.value.trim(),
    startWords: (text) => startWords(draft, text),
    addDraft: (text) => addDraft(draft, text),
  };
}
