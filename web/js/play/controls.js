// What the player does to the board and with the keys: a click on the board (walk, attack, pick up, travel after
// a confirm; on a person or creature outside a fight, "<Name>, " starts the words to them; while an entry of the
// panel is chosen, only its use on a figure, and one use lets go of it: docs/action-panel.md section 5.1), End turn, and the
// player's keys (core/keymap.js, Settings > Keys): skip the line being spoken (N), hold to talk (V), End my turn
// (no key at first: it presses the turn bar's End turn button, only when the bar shows my turn), Sneak (Z: it
// presses the panel's Sneak tile, there only outside a fight). Every action is a request; a refusal's reason shows
// as a toast at the pointer (or at the top for End turn and Sneak).
//
//   wireControls({states, composer, mic, player, timeline, post, zoneExits(), chosenAttack(), letGo()?, target?,
//                 turnbar?, toast?})   letGo(): the chosen entry was used (the server took it): the choice lets
//     go of it; toast: ui/toast.js by default
//     -> {onPick(pick), onEndTurn(seat), onUse(seat, item), onSneak(seat, on)}   chosenAttack(): the attack bar's
//     chosen item, or null; onUse: an entry aimed at the hero itself, used from the bar (attack {seat, attack,
//     target: the hero}); onSneak: POST /api/sneak {seat, on} (docs/sight-and-sneak.md section 2)
//     target: where the keys are heard (the window); turnbar(): the #turnbar element, or null

import { slotOfBody } from "../ui/attacks.js";
import { clickIntent } from "../ui/clicks.js";
import { confirmAt } from "../ui/confirm.js";
import { toast as pageToast } from "../ui/toast.js";
import { keyAction } from "./keys.js";
import { pageSfx } from "./sfx.js";
import { actionOfKey } from "../core/keymap.js";

const MODALS = ["levelUp", "confirm", "watchGate", "gamemenu", "settings", "heroWindow"];

function typingIn(target) {
  if (!target || !target.tagName) return false;
  return ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName) || Boolean(target.isContentEditable);
}

function playInputBlocked() {
  const doc = globalThis.document;
  if (!doc) return false;
  const view = doc.body?.dataset?.view;
  if (view && view !== "play") return true;
  if (typeof doc.getElementById !== "function") return false;
  return MODALS.some((id) => {
    const node = doc.getElementById(id);
    return Boolean(node && !node.hidden);
  });
}

// The text box's own field (#draft): only there may skip take a key while the box is empty. In any other field
// (the name question, a settings field) every letter is typed.
function inDraft(target) {
  return Boolean(target) && target.id === "draft";
}

function pageTurnbar() {
  return globalThis.document?.getElementById?.("turnbar") || null;
}

// The End turn button of the turn bar when the bar shows my turn, else null.
function myEndTurn(turnbar) {
  const bar = turnbar();
  if (!bar || bar.hidden || !bar.classList.contains("mine")) return null;
  const end = bar.querySelector(".end");
  return end && !end.hidden ? end : null;
}

// The panel's Sneak tile when the panel shows it (outside a fight), else null.
function sneakTile(turnbar) {
  const bar = turnbar();
  if (!bar || bar.hidden) return null;
  return bar.querySelector(".sneak");
}

// Only while something plays: a skip with nothing playing would leave the next reply unvoiced.
function skipAll(player, timeline) {
  if (timeline.current()) player.skipAll();
}

function wireSkipButton(player, timeline) {
  const button = globalThis.document?.getElementById?.("skipAll");
  if (button) button.addEventListener("click", () => skipAll(player, timeline));
}

// One key's action: the button it presses or the thing it starts.
function runKey(action, event, { mic, player, timeline, turnbar }) {
  const press = (button) => {
    if (button) event.preventDefault();
    if (button) button.click();
  };
  if (action === "skip") {
    event.preventDefault();
    player.skip();
  } else if (action === "skipAll") {
    event.preventDefault();
    skipAll(player, timeline);
  } else if (action === "talk") {
    event.preventDefault();
    mic.start();
  } else if (action === "endTurn") {
    press(myEndTurn(turnbar));
  } else if (action === "sneak") {
    press(sneakTile(turnbar));
  }
}

function wireKeys({ composer, mic, player, timeline, target, turnbar }) {
  target.addEventListener("keydown", (event) => {
    if (playInputBlocked()) return;
    const current = timeline.current();
    const context = {
      typing: typingIn(event.target),
      boxEmpty: inDraft(event.target) && composer.boxEmpty(),
      speaking: Boolean(current && current.kind === "line"),
    };
    runKey(keyAction(event, context), event, { mic, player, timeline, turnbar });
  });
  target.addEventListener("keyup", (event) => {
    if (actionOfKey(event) === "talk") mic.stop();
  });
  target.addEventListener("blur", () => mic.stop());
}

export function wireControls(deps) {
  const { states, composer, mic, player, timeline, post, zoneExits, chosenAttack } = deps;
  const target = deps.target || globalThis;
  const toast = deps.toast || pageToast;
  wireKeys({ composer, mic, player, timeline, target, turnbar: deps.turnbar || pageTurnbar });
  wireSkipButton(player, timeline);

  let using = false; // a use of the chosen entry is on its way: a second click sends nothing again

  // One use lets go of the entry (the next blow is chosen again), but only of the entry it used: the player may
  // have chosen another one while the answer was on its way.
  function letGoOf(used) {
    const still = chosenAttack();
    if (still && still.id === used.id && deps.letGo) deps.letGo();
  }

  async function useChosen(intent, at) {
    const used = chosenAttack();
    using = true;
    try {
      const answer = await post(intent.route, intent.body);
      if (!answer.ok) return toast(answer.error, { at });
      if (used) letGoOf(used);
    } finally {
      using = false;
    }
  }

  async function onPick(pick) {
    const intent = clickIntent(states.latest, composer.seat(), pick, zoneExits(), chosenAttack());
    if (!intent) return;
    pageSfx.play("pick"); // the click on the board asked for something: a walk, a blow, a thing, a word
    if (intent.talk) return composer.startWords(intent.talk);
    const at = { x: pick.x, y: pick.y };
    if (intent.hint) return toast(intent.hint, { at, calm: true }); // an entry is chosen: no walk by mistake
    if (intent.uses) return using ? undefined : useChosen(intent, at);
    if (intent.ask && !(await confirmAt(intent.ask, at))) return;
    const answer = await post(intent.route, intent.body);
    if (!answer.ok) return toast(answer.error, { at });
  }

  // An entry aimed at the hero itself (Second Wind, a self buff): its click on the bar uses it on the hero.
  async function onUse(seat, item) {
    if (using) return;
    const mine = ((states.latest && states.latest.seats) || []).find((s) => s.id === seat);
    if (!mine) return;
    const body = { seat, attack: item.id, target: mine.hero };
    const slot = slotOfBody(item);
    if (slot !== null) body.slot = slot;
    using = true;
    try {
      const answer = await post("attack", body);
      if (!answer.ok) toast(answer.error);
    } finally {
      using = false;
    }
  }

  async function onEndTurn(seat) {
    const answer = await post("end_turn", { seat });
    if (!answer.ok) toast(answer.error);
    return Boolean(answer.ok);
  }

  async function onSneak(seat, on) {
    const answer = await post("sneak", { seat, on });
    if (!answer.ok) toast(answer.error);
  }

  return { onPick, onEndTurn, onUse, onSneak };
}
