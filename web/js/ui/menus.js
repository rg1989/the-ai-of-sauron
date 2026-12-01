// The menu screens of the page (docs/SPEC.md 5b): the host's title, "Choose your story" and the name question,
// and the guest's waiting screen. Which one shows is web/js/ui/views.js viewOf; this module keeps the host's own
// place in them (local) and the kind of game he is making (mode), and sends the commands: "new" {campaign, mode}
// and "name". A new game over a game in play starts at once (it is kept as a save). The tab's "entered" mark (makeEntered) is set by
// Continue, by a new game this tab made and by a new game started elsewhere while the tab is open; the menu phase
// and Leave game clear it. refresh() asks main.js to render the page again after a change that is this tab's own.
//
//   makeMenus({nodes, me, latest(), post, toast, settings, entered, refresh()})
//     -> {latest(state, before), view(), act(action), toTitle()}
//     action: "up" | "down" | "enter" | "back" (web/js/ui/menu-keys.js)

import { MENU_VIEWS, titleEntries, viewOf } from "./views.js";
import { isHost, portraitOf } from "./seats.js";
import { makeMenuList } from "./menu-list.js";
import { makeStories } from "./stories.js";
import { makeSavesScreen } from "./saves-screen.js";
import { pointOf } from "./point.js";

const SCREENS = ["title", "stories", "saves", "name", "waiting"];

function hostName(state) {
  const host = ((state && state.players) || []).find((p) => p.host);
  return host && host.name ? host.name : "The host";
}

function paintScreens(nodes, state, now, mode) {
  nodes.root.hidden = !MENU_VIEWS.has(now);
  for (const name of SCREENS) nodes[name].hidden = now !== name;
  nodes.storiesKicker.textContent = mode === "multiplayer" ? "Multiplayer" : "New Adventure";
  nodes.waitingLine.textContent = `${hostName(state)} is choosing a story.`;
}

function paintAll({ nodes, state, view, mode, title, stories }) {
  paintScreens(nodes, state, view, mode);
  title.render(titleEntries(state));
  stories.render(state && state.campaigns);
}

// A new game started elsewhere (another tab of the host, a script) takes this tab along; the menu phase (Back in
// the lobby) brings it to the title. Returns true when the host's own place goes back to the title.
function follow(state, before, { me, entered }) {
  if (!isHost(state, me.id)) return false;
  if (state.phase !== "menu") {
    if (before && state.game !== before.game) entered.set(true);
    return false;
  }
  if (!entered.get() && !(before && before.phase !== "menu")) return false;
  entered.set(false);
  return true;
}

// The name question of Multiplayer: an empty name is not sent; a refusal shows under the box.
function makeNameAsk({ nodes, me, post, done }) {
  async function send(event) {
    if (event && event.preventDefault) event.preventDefault();
    const name = nodes.nameInput.value.trim();
    if (!name) {
      nodes.nameNote.textContent = "Type the name your friends will see.";
      return;
    }
    const answer = await post("name", { name });
    if (!answer.ok) {
      nodes.nameNote.textContent = answer.error;
      return;
    }
    me.name = name;
    done();
  }
  nodes.nameForm.addEventListener("submit", send);
  return function prepare() {
    nodes.nameInput.value = me.name || "";
    nodes.nameNote.textContent = "";
    nodes.nameInput.focus();
  };
}

// "Play this story" plays it, asking nothing (owner, 2026-11-22; a game in play is kept as a save first:
// game/table/choosing.py keep_old); a refusal says why at the button. The tab enters only once
// the snapshot is the new game's: an answer that comes before that beat leaves the cards up, and follow() enters
// the tab when the beat comes (a repaint from the old snapshot would flash the old game or the title).
function makePlay({ latest, post, toast, mode, done }) {
  return async function play(campaign, event, button) {
    const state = latest();
    const was = state && state.game;
    const at = pointOf(event, button);
    const answer = await post("new", { campaign, mode: mode() });
    if (!answer.ok) return toast(answer.error, { at });
    const now = latest();
    if (now && now.game !== was) done();
  };
}

// Up, Down and Enter on a screen's list of buttons (the title's entries, the stories' buttons).
function listKeys(list) {
  return { up: () => list.step(-1), down: () => list.step(1), enter: () => list.pick() };
}

function wireButtons(nodes, back, settings) {
  nodes.storiesBack.addEventListener("click", back);
  nodes.savesBack.addEventListener("click", back);
  nodes.nameBack.addEventListener("click", back);
  nodes.waitingSettings.addEventListener("click", () => settings.open("sound"));
}

// The Load screen: each save's story card (its cover) and its character's portrait (ui/saves-screen.js).
function loadScreen({ nodes, latest, post, toast, enter }) {
  return makeSavesScreen({
    list: nodes.savesList,
    search: nodes.savesSearch,
    post,
    toast,
    onLoaded: enter,
    campaigns: () => (latest() && latest().campaigns) || [],
    portrait: (hero) => portraitOf(hero, latest()),
  });
}

// Continue in the menu: the newest save (after a restart, the game that was in play: game/table/slots.py).
async function loadNewest({ latest, post, toast, enter }) {
  const last = latest() && latest().last_save;
  const answer = last ? await post("load", { slot: last.id }) : { ok: false };
  if (answer.ok) enter();
  else if (answer.error) toast(answer.error);
}

// The title's entries (web/js/ui/views.js titleEntries): what each one opens.
function titleChoices({ enter, showStories, showSaves, askName, me, settings, loadLast }) {
  return {
    "continue": enter,
    "continue-save": loadLast, // the newest save: after a restart, the game that was in play
    "new": () => showStories("solo"),
    "load": showSaves,
    "multi": () => (me.name ? showStories("multiplayer") : askName()),
    "settings": () => settings.open("sound"),
  };
}

export function makeMenus(deps) {
  const { nodes, me, latest, post, toast, settings, entered, refresh } = deps;
  let local = "title";
  let mode = "solo";
  const view = () => viewOf(latest(), { meId: me.id, entered: entered.get(), local });

  const paint = () => paintAll({ nodes, state: latest(), view: view(), mode, title, stories });

  function go(next) {
    local = next;
    paint();
    refresh();
  }

  function enter() {
    entered.set(true);
    go("title");
  }

  function showStories(kind = mode) {
    mode = kind;
    go("stories");
    stories.first();
  }

  function askName() {
    mode = "multiplayer";
    go("name");
    prepareName();
  }

  const prepareName = makeNameAsk({ nodes, me, post, done: () => showStories() });
  const loadLast = () => loadNewest({ latest, post, toast, enter });
  const ways = { enter, showStories, showSaves: () => showSaves(), askName, loadLast };
  const choices = titleChoices({ ...ways, me, settings });
  const back = () => local !== "title" && go("title");
  const title = makeMenuList(nodes.titleMenu, (id) => choices[id]());
  const play = makePlay({ latest, post, toast, mode: () => mode, done: enter });
  const stories = makeStories(nodes.storyCards, play, nodes.storiesBack);
  const savesScreen = loadScreen({ nodes, latest, post, toast, enter });
  const showSaves = () => {
    go("saves");
    savesScreen.open();
  };
  const leave = (to) => entered.set(false) || to();
  wireButtons(nodes, back, settings);
  const keys = { title: listKeys(title), stories: listKeys(stories), saves: savesScreen };

  return {
    latest(state, before) {
      if (follow(state, before, { me, entered })) local = "title";
      paint();
    },
    view,
    act(action) {
      if (action === "back") return back();
      const screen = keys[view()];
      if (screen && screen[action]) screen[action]();
    },
    toTitle: () => leave(() => go("title")),
    toSaves: () => leave(showSaves),
  };
}
