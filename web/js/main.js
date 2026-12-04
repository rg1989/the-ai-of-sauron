// The play screen, wired. The screen renders the server's snapshot and never decides whose turn it is, who owns
// what, or where anything stands. It keeps two states (play/states.js): "latest", from the newest beat received,
// drives the floor, the turn bar and every control; "shown", the state of the beat being played, drives the
// board. Beats play one at a time in seq order (play/session.js, play/timeline.js); after each one the screen
// shows its state and tells the server it was heard. Which screen shows (the title, the stories, the lobby, the
// play screen, ...) is the page's view (ui/views.js, ui/page-menus.js; docs/SPEC.md 5b); the settings panel
// (ui/settings/) is made once here and opened from the title, the waiting screen and the game menu.

import { byId } from "./ui/dom.js";
import { post, postAudio, getJson } from "./net/api.js";
import { openStream } from "./net/stream.js";
import { keepName, keptName, nameFromUrl, nameToSend } from "./net/me.js";
import { makeHeard } from "./net/heard.js";
import { makeSession, streamHandlers } from "./play/session.js";
import { makeStates } from "./play/states.js";
import { soundFlags } from "./play/timing.js";
import { makeVoice } from "./play/audio.js";
import { addZoneMusic, makeMusic, neverFrom } from "./play/page-music.js";
import { createPlayer } from "./play/player.js";
import { makeScreen } from "./play/screen.js";
import { wireControls } from "./play/controls.js";
import { makeSubtitles } from "./ui/subtitles.js";
import { makeLog } from "./ui/log.js";
import { makeRollCard } from "./ui/dice.js";
import { makeCutscene } from "./ui/cutscene.js";
import { makePageCurtain } from "./play/curtain.js";
import { makeHud } from "./ui/hud.js";
import { makeComposer } from "./ui/composer.js";
import { makeMic } from "./ui/mic.js";
import { makeTurnbar } from "./ui/turnbar.js";
import { panelView } from "./ui/panel-view.js";
import { makeReplies } from "./ui/replies.js";
import { makeLobby } from "./ui/lobby.js";
import { makeLobbyFoot } from "./ui/lobby-foot.js";
import { makeInterlude } from "./ui/interlude.js";
import { makeNotes } from "./ui/notes.js";
import { isHost, portraitOf } from "./ui/seats.js";
import { makeBoardView } from "./ui/board-view.js";
import { makeThinking } from "./ui/thinking.js";
import { makeCompass } from "./ui/compass.js";
import { makeMinimap } from "./ui/minimap.js";
import { makeOffline } from "./ui/offline.js";
import { toast } from "./ui/toast.js";
import { makeAttackChoice } from "./ui/attacks.js";
import { installProbe } from "./play/probe.js";
import { makeHolds } from "./play/holds.js";
import { makeSettings } from "./ui/settings/index.js";
import { makePageMenus } from "./ui/page-menus.js";
import { makeMenuArt } from "./ui/menu-art.js";
import { makeEmbers } from "./ui/embers.js";
import { makeBackdrop } from "./ui/backdrop.js";
import { wireBoardHover } from "./ui/board-hover.js";
import { makeLevelUp } from "./ui/heroes/levelup.js";
import { makeRestNote } from "./ui/heroes/rest-note.js";
import { makeLevelWait } from "./ui/heroes/level-wait.js";
import { wireWindows } from "./play/windows.js";
import { wireStates } from "./play/state-wiring.js";

function storage() {
  try {
    return localStorage;
  } catch {
    return null;
  }
}

const me = { id: null, name: "" };
const meId = () => me.id;
const states = makeStates();
const holds = makeHolds(); // off unless a scripted look asks (play/probe.js)
const voice = makeVoice(byId("voice"), soundFlags(location.search, storage()));
const isHero = (id) => ((states.latest && states.latest.seats) || []).some((s) => s.hero === id);
const speakerKind = (by) => (by === "narrator" ? "narrator" : isHero(by) ? "player" : "figure");
const isMine = (id) =>
  ((states.latest && states.latest.seats) || []).some((s) => s.hero === id && s.played_by === me.id);

// A name this page gives (the lobby's field, Multiplayer's name question) is kept, so it is given again after a
// server restart (net/me.js).
async function postName(kind, body) {
  const answer = await post(kind, body);
  if (kind === "name" && answer.ok) keepName(body.name);
  return answer;
}

let controls = null;
let lastHeard = 0; // the last seq this screen played (for play/probe.js)
const choice = makeAttackChoice(); // the panel's chosen entry: none until the player chooses
const subtitles = makeSubtitles(byId("subtitle"), { speed: () => voice.speed() }); // the words keep pace
// The level-up card (docs/heroes.md section 6): it follows the level_up cue the player plays on the board.
const levelUp = makeLevelUp({ root: byId("levelUp"), latest: () => states.latest, meId, post });
const restNote = makeRestNote(byId("restNote"));
const log = makeLog({
  list: byId("logList"),
  button: byId("logBtn"),
  close: byId("logClose"),
  peek: byId("backlogList"),
});
// A speaker's face in a cutscene: a hero's portrait, else the painted face of the figure's model (art/faces/).
function faceOf(id) {
  const state = states.latest;
  const figure = ((state && state.figures) || []).find((f) => f.id === id);
  if (!figure) return null;
  if (figure.side === "hero") return portraitOf(id, state);
  return figure.model ? `/art/faces/${figure.model}.jpg` : null;
}
const cutscene = makeCutscene({ card: byId("titlecard"), bars: byId("cutscene"), faceOf });
const hud = makeHud({
  zone: byId("zone"),
  thinking: byId("thinking"),
  mute: byId("muteBtn"),
  corner: byId("corner"),
  gate: byId("soundGate"),
  fault: byId("fault"),
  voice,
  watchers: byId("watchers"),
  meId,
});
// The title music and the old game's backdrop with its embers on the menu screens, a zone's music in play
// (play/page-music.js; docs/SPEC.md 5b). Sound off silences the music too; ?mute=1 never plays it.
const music = makeMusic(byId("music"), {
  never: neverFrom(location.search),
  soundOn: !voice.muted(),
  onFault: hud.fault,
});
addZoneMusic(music, byId("titlecard"), { voice, states }); // Sound off reaches it through the voice's mute
const backdrop = makeBackdrop({
  art: makeMenuArt({ root: byId("menubg"), layers: [byId("kbA"), byId("kbB")], onFault: hud.fault }),
  embers: makeEmbers(byId("embers")),
  music,
});
const boardView = makeBoardView(byId("board"), {
  onPick: (pick) => controls.onPick(pick),
  onMenu: (click) => windows.rightClick.board(click), // a right click: the game's own menu (play/windows.js)
  isMine,
  kindOf: speakerKind,
  onFault: hud.fault,
  onZone: (zone) => hud.setZone(zone.name),
  aiming: () => Boolean(chosenAttack()), // no walk square while an entry is chosen
});
// The curtain (play/curtain.js): the board loads last and nothing shows it, or the controls, before it stands.
const curtain = makePageCurtain({ boardView, screen: () => screen, latest: () => states.latest });
makeCompass(byId("compass"), () => boardView.yaw());
makeMinimap(byId("minimap"), {
  state: () => states.latest,
  zone: () => boardView.zone(),
  exits: () => boardView.exits(),
  yaw: () => boardView.yaw(),
  meId: () => me.id,
});
const composer = makeComposer({
  form: byId("composer"),
  draft: byId("draft"),
  picker: byId("heroPick"),
  note: byId("composerNote"),
  meId,
  post,
  onSeat: () => states.latest && screen.latest(states.latest), // screen and heroes: made below, used later
});
const mic = makeMic({
  button: byId("mic"),
  seat: composer.seat,
  postAudio,
  onText: composer.addDraft,
  note: composer.note,
});
const parts = {
  composer,
  boardView,
  turnbar: makeTurnbar({
    strip: byId("initiative"),
    bar: byId("turnbar"),
    heroCard: byId("heroCard"), // the hero's own card, bottom left (css/hero-card.css)
    onEndTurn: (seat) => controls.onEndTurn(seat),
    onUse: (seat, item) => controls.onUse(seat, item),
    onSneak: (seat, on) => controls.onSneak(seat, on),
    onHero: (hero) => heroes.open(hero, "sheet"),
    choice,
  }),
  replies: makeReplies({ root: byId("replies"), say: (text) => composer.say(text) }),
  hud,
  lobby: makeLobby({
    name: byId("myName"),
    heroes: byId("heroes"),
    players: byId("players"),
    wait: byId("lobbyWait"),
    note: byId("lobbyNote"),
    begin: byId("begin"),
    back: byId("lobbyBack"),
    story: byId("lobbyStory"),
    invite: byId("lobbyInvite"),
    meId,
    post: postName,
  }),
};
const player = createPlayer({
  voice: holds.voice(voice),
  subtitles,
  log,
  dice: holds.dice(makeRollCard(byId("rollcard"))),
  cutscene,
  board: boardView,
  toast: (text) => toast(text),
  note: (text) => toast(text, { calm: true, ms: 7000 }),
  speakerKind,
  levelUp,
  curtain,
});
const session = makeSession({
  me,
  states,
  player: holds.player(player),
  heard: makeHeard((seq) => {
    lastHeard = Math.max(lastHeard, seq);
    return post("heard", { seq });
  }),
  voice,
  subtitles,
  cutscene,
  log,
  lobby: parts.lobby,
  speakerKind,
  curtain,
});
// The panel's chosen entry: on my turn, or outside a fight (a blow starts one with it); none on another's turn.
function chosenAttack() {
  const view = panelView({ latest: states.latest, shown: states.shown, meId: me.id, seat: composer.seat() });
  return view && view.active ? choice.chosen(view.current, view.attacks) : null;
}

controls = wireControls({
  states,
  composer,
  mic,
  player,
  timeline: session.timeline,
  post,
  zoneExits: () => boardView.exits(),
  chosenAttack,
  letGo: () => windows.letGo(), // one use lets go of the chosen entry
});

// The pointer over the board: the name label, a chosen cone's squares, and Shift's watch of a figure.
const hover = wireBoardHover({
  canvas: byId("board"),
  tip: byId("hoverTip"),
  boardView,
  latest: () => states.latest,
  seat: () => composer.seat(),
  chosenAttack,
  get: getJson,
});

// The panel and the pointer after the chosen entry changed (a tile, the book, a right click, Esc, a use).
function repaint() {
  if (states.latest) screen.latest(states.latest);
  hover.label.refresh();
}

// The hero windows (C, I, K, a party card) and the right click's menu (docs/action-panel.md section 5.2). Made
// before the menu keys (ui/page-menus.js), so that Esc closes the right click's menu, lets go of a chosen entry
// or closes a hero window, and only then opens the game menu.
const windows = wireWindows({
  states,
  me,
  composer,
  choice,
  post,
  levelUp,
  boardView,
  chosenAttack,
  controls: () => controls,
  repaint,
});
const heroes = windows.heroes;

const settings = makeSettings({
  root: byId("settings"),
  post,
  get: getJson,
  latest: () => states.latest,
  isHost: () => isHost(states.latest, me.id),
  voice,
  music,
  toast,
  onChange: () => pageMenus.pauseChanged(), // in play the settings opened from the game menu pause the table
});
const repaintScreen = () => {
  if (states.latest) screen.latest(states.latest);
  if (states.shown) screen.shown(states.shown);
};
const screen = makeScreen({ parts, meId, viewOf: () => pageMenus.view(), onView: backdrop.show, curtain });
const pageMenus = makePageMenus({
  states,
  me,
  post: postName,
  settings,
  voice,
  log,
  refresh: () => (screen.started() ? repaintScreen() : curtain.behind(repaintScreen)), // the board's first showing
});
wireStates(states, { pageMenus, screen, settings, heroes, rightClick: windows.rightClick, restNote });
const lobbyFoot = makeLobbyFoot({ post, meId }); // the difficulty, a mature act's scenes and agreement
const levelWait = makeLevelWait((text) => toast(text, { calm: true }), isMine); // a level held back by choices
const thinking = makeThinking({ bubble: byId("typing"), board: boardView }); // the DM's typing bubble
states.onLatest((state) =>
  [lobbyFoot, log, levelWait, levelUp, thinking].forEach((part) => part.render(state)),
);
const interlude = makeInterlude(byId("interlude")); // a mature act's interlude card, from the shown beat's state
states.onShown((state) => interlude.render(state));
const notes = makeNotes((text) => toast(text, { calm: true })); // the difficulty's, the heat's and the quests' notes
installProbe({ me, states, timeline: session.timeline, boardView, holds, lastHeard: () => lastHeard, music });

async function boot() {
  let who = await getJson("/api/me");
  const name = nameToSend({ url: nameFromUrl(), server: who && who.name, kept: keptName() });
  if (name && (await post("name", { name })).ok) who = await getJson("/api/me");
  if (who) Object.assign(me, who);
  let stream = null;
  const offline = makeOffline(byId("offline"), { retry: () => stream && stream.reopen() });
  const savedName = () => nameFromUrl() || keptName();
  const latest = () => states.latest;
  stream = openStream(streamHandlers({ notes, session, post, offline, savedName, latest, isHost }));
}

// Every module of the page ran: the load-fault script of index.html stays quiet (and takes back a fault it showed).
if (window.dmLoad) window.dmLoad();
else window.dmLoaded = true;
boot();
