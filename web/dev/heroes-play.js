// The script of web/dev/heroes-play.html: the second round's parts of the play screen on the hero fixtures and the
// action panel (docs/action-panel.md) with the composer and the DM's ready replies, wired as web/js/main.js wires
// them, with a fake server and a panel of buttons (and the same as a query, for scripted screenshots).

import { ME, heroState } from "./fixtures/heroes.js";
import { LEVEL_BEATS, ROLL_BEATS, inFight, withPicks } from "./fixtures/hero-play.js";
import { panelScene, readyHeroes } from "./panel-scenes.js";
import { makePlayServer } from "./hero-play-server.js";
import { makeHeroWindows } from "../js/ui/heroes/hero-window.js";
import { makeLevelUp } from "../js/ui/heroes/levelup.js";
import { makeRestNote } from "../js/ui/heroes/rest-note.js";
import { wirePartyClicks } from "../js/ui/heroes/party-click.js";
import { makeTurnbar } from "../js/ui/turnbar.js";
import { makeAttackChoice } from "../js/ui/attacks.js";
import { turnView } from "../js/ui/turns.js";
import { panelView } from "../js/ui/panel-view.js";
import { makeReplies, repliesView } from "../js/ui/replies.js";
import { makeComposer } from "../js/ui/composer.js";
import { makeRollCard } from "../js/ui/dice.js";
import { renderParty } from "../js/ui/party.js";
import { partyCards, portraitOf } from "../js/ui/seats.js";
import { toast } from "../js/ui/toast.js";
import { keyAction } from "../js/play/keys.js";

const byId = (id) => document.getElementById(id);
const state = readyHeroes(heroState());
const choice = makeAttackChoice();
const rollCard = makeRollCard(byId("rollcard"));

function paint() {
  renderParty(byId("party"), partyCards(state, ME), (id) => id.replace(/-/g, " "));
  composer.render(state);
  turnbar.strip(turnView(state, ME));
  turnbar.bar(panelView({ latest: state, shown: state, meId: ME, seat: composer.seat() }));
  replies.render(repliesView(state, ME));
  restNote.render(state);
  windows.render(state);
}

const server = makePlayServer(state, paint);
const post = server.post;
const levelUp = makeLevelUp({ root: byId("levelUp"), latest: () => state, meId: () => ME, post });
const restNote = makeRestNote(byId("restNote"));
const composer = makeComposer({
  form: byId("composer"),
  draft: byId("draft"),
  picker: byId("heroPick"),
  note: byId("composerNote"),
  meId: () => ME,
  post,
  onSeat: () => paint(),
});
const replies = makeReplies({ root: byId("replies"), say: (text) => composer.say(text) });
const turnbar = makeTurnbar({
  strip: byId("initiative"),
  bar: byId("turnbar"),
  onEndTurn: (seat) => post("end_turn", { seat }),
  onUse: async (seat, item) => {
    const hero = state.seats.find((s) => s.id === seat).hero;
    const answer = await post("attack", { seat, attack: item.id, target: hero });
    if (!answer.ok) toast(answer.error);
  },
  onHero: (hero) => windows.open(hero, "sheet"),
  onSneak: async (seat, on) => {
    const answer = await post("sneak", { seat, on });
    if (!answer.ok) toast(answer.error);
  },
  choice,
});

// The Sneak key (Z) presses the panel's Sneak tile, as web/js/play/controls.js does.
window.addEventListener("keydown", (event) => {
  const typing = ["INPUT", "TEXTAREA", "SELECT"].includes(event.target.tagName);
  if (keyAction(event, { typing, boxEmpty: true, speaking: false }) !== "sneak") return;
  document.querySelector("#turnbar:not([hidden]) .sneak")?.click();
});
const windows = makeHeroWindows({
  root: byId("heroWindow"),
  latest: () => state,
  meId: () => ME,
  post,
  toast,
  portraitOf,
  canOpen: () => true,
  heroForKeys: () => "roman",
  levelUp,
});
wirePartyClicks(byId("party"), (hero) => windows.open(hero, "sheet"));

const USED = { action: { action: true }, bonus: { bonus: true }, both: { action: true, bonus: true } };

// The card of one tile, open as the pointer would open it (for scripted screenshots).
function openTip(id) {
  const tile = [...document.querySelectorAll("#turnbar .tile")].find((node) => node.dataset.id === id);
  if (tile) tile.dispatchEvent(new PointerEvent("pointerenter"));
}

function pickSeat(seat) {
  const picker = byId("heroPick");
  picker.value = seat;
  picker.dispatchEvent(new Event("change"));
}

function scene(query) {
  if (query.get("picks") === "1") withPicks(state);
  if (query.get("turn")) inFight(state, query.get("turn"), USED[query.get("used")] || {});
  panelScene(state, query);
  if (query.get("rest")) state.rest = query.get("rest");
  sneakers(query.get("sneak"));
  paint();
  if (query.get("seat")) pickSeat(query.get("seat"));
  if (query.get("tip")) openTip(query.get("tip"));
  if (query.get("roll")) rollCard.show(ROLL_BEATS[Number(query.get("roll"))]);
  const level = query.get("level");
  if (level === "all") LEVEL_BEATS.forEach((beat) => levelUp.show(beat));
  else if (level) levelUp.show(LEVEL_BEATS[Number(level)]);
  if (query.get("hero")) windows.open(query.get("hero"), query.get("view") || "sheet");
}

// ?sneak=roman,nina: those heroes sneak (outside a fight); no list leaves them as they are.
function sneakers(list) {
  if (!list) return;
  const ids = list.split(",");
  for (const figure of state.figures) figure.sneaking = ids.includes(figure.id);
}

function button(text, run) {
  const node = document.createElement("button");
  node.className = "plain";
  node.textContent = text;
  node.addEventListener("click", run);
  byId("devPanel").append(node);
}

function panel() {
  for (const hero of ["roman", "dottie-ironmuffin", "nettle-quickpocket", "nina"]) {
    button(`Turn: ${hero}`, () => {
      inFight(state, hero);
      paint();
    });
  }
  button("No fight", () => {
    state.fight = null;
    readyHeroes(state);
    paint();
  });
  button("Ready replies", () => {
    panelScene(state, new URLSearchParams("replies=1"));
    paint();
  });
  ROLL_BEATS.forEach((beat, i) => button(`Roll ${i}: ${beat.what}`, () => rollCard.show(beat)));
  button("Hide roll", () => rollCard.hide());
  button("Picks wait", () => {
    withPicks(state);
    paint();
  });
  LEVEL_BEATS.forEach((beat) => button(`Level up: ${beat.who}`, () => levelUp.show(beat)));
  for (const kind of ["short", "long", null]) {
    button(kind ? `Rest: ${kind}` : "End the rest", () => {
      state.rest = kind;
      paint();
    });
  }
  button("Refuse the next command", () => (server.refuse = "Not now: a foe has noticed the party."));
}

const query = new URLSearchParams(location.search);
if (query.get("panel") === "0") byId("devPanel").dataset.hide = "1";
panel();
scene(query);
window.playDev = {
  state,
  server,
  scene: (text) => scene(new URLSearchParams(text)),
  roll: (i) => rollCard.show(ROLL_BEATS[i]),
  level: (i) => levelUp.show(LEVEL_BEATS[i]),
  open: windows.open,
  tip: openTip,
  ready: true,
};
