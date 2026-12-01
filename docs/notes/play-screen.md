# The play screen (web/index.html, web/css, web/js/{main,net,play,ui}, tools/mockserver.py + tools/mock)

## What is built

- **One page, two phases**: the lobby (`phase: "lobby"`) and play. Both are drawn from the server's snapshot. Plain
  ES modules, no build step. The 3D board is a full-window canvas behind the HUD.
- **Two states** (`play/states.js`). `latest` is the newest snapshot. It drives the phase, the lobby, the composer,
  the floor, the turn bar with End turn and the thinking mark. `shown` is the state of the beat being played. It
  drives the board, the party cards, the initiative strip and the turn ring. The screen never decides whose turn
  it is or who owns what.
- **The stream** (`play/session.js`). A hello resets the timeline to its `state.seq`, shows its state, and reports
  that seq heard at once. A beat becomes `latest` when it arrives, then plays in turn. After it plays, its state
  is shown (the board syncs it) and its seq is reported heard (`net/heard.js`).
- **The timeline** (`play/timeline.js`, pure) plays beats one at a time in seq order. A beat that returns a promise
  holds the queue. The 60 s limit is a last resort only. When it runs out it calls `cancel(beat)`: the voice
  stops and the card goes, so two beats never play at once.
- **The player** (`play/player.js`):
  - line: the subtitle with the name, `figures.speaking(id)`, then the voice
  - roll: the roll card for 1.6 s
  - cue: `figures.cue(beat)`
  - cutscene: the title card for 2.5 s, then the letterbox until the off beat
  - before each beat: the camera aim (`board.frame`), and a wait until the board is idle
  Only the beat the timeline plays now can start. A cancelled beat never starts late.
- **The board's steps** (`ui/board-steps.js`): zone load, then sync, then cue, in order. Nothing runs before the
  board has started, so a cue that comes right after Begin waits and is played. Each step has a cap: 15 s, 45 s
  for a zone load, 1 s a square for a walk. A stuck step (for example a walk in a hidden tab, where the frame loop
  stops) is logged and the board goes on.
- **Sound** (`play/audio.js`): one `<audio>` element. A line ends when its audio ends. It ends after its ms when
  muted, before the first click, or when the audio fails. It ends at 20 s if the audio never starts, and a few
  seconds after its length if the end never comes. `?mute=1` / `localStorage.muted`, `?speed=n`.
- **Camera** (`ui/framing.js`, pure). It follows my hero's walk. It frames who speaks (a figure, not a player's own
  words or the narrator), who rolls, the figure of an attack, hit, miss, drop, burst or flee cue, and the figure
  whose turn begins, but only when they are off screen. It opens on my hero when a zone loads.
- **Turns** (`ui/turns.js`, `ui/turnbar.js`): nothing about turns outside a fight. In a fight there is an
  initiative strip (from `shown`) and a turn bar (from `latest`). On my turn the bar shows "Your turn: X", the
  action, the squares left, and End turn, always there and enabled. The bar's nodes are made once and only
  updated, so a state that arrives mid-click does not lose the click.
- **Composer, mic, clicks, HUD, lobby**: as before (see Exports). The zone name and the exits now come from the zone
  file the board loaded. A board, catalog or zone that fails to load shows a fault box on screen (`#fault`).

## Review findings (second pass)

1. Hello never reported heard: **fixed**. `session.hello` reports `state.seq`. Seen on screen: a reloaded tab posts
   `/api/heard` 4 ms after `/api/me`. The mock no longer gives a joining screen a beat of its own (the join's state
   beat goes out before its hello).
2. A stuck board step froze the board and later beats fired out of order: **fixed**. There are per-step caps
   (`board-steps.js`), the player plays only its live beat, and the timeline cancels on its limit. Seen: a hidden
   host tab logged "A board step took longer than 15000 ms; the board goes on" and kept playing.
3. The 25 s limit cut a late voice: **fixed**. The limit is now 60 s with cancel, and the voice bounds itself
   (start limit, then its length plus 4 s). Test: a voice that starts at 15 s plays to its end at 26 s.
4. The camera missed attacks and moved for players' words: **fixed** (`framing.js`). Seen at 1280x720: Nina's
   "I pass" in the tower did not move the host's camera. On Roman's turn it framed Roman, and Gorp's roll, hit and
   burst played in view on both screens.
5. Rebuilt End turn / Take buttons lost clicks: **fixed**. The turn bar keeps its nodes. The lobby cards and party
   cards are made again only when what they show changes. Tests: turnbar and lobby.
6. Failed heard POST never retried: **fixed**. The newest seq is sent again after 1.5 s, up to 6 tries, unless a
   newer seq comes. `{ok: false}` and rejections both count as failures.
7. Board load failure was silent, and early cues were dropped: **fixed**. The `#fault` box names the missing file
   (seen: "The zone "thimblewick" could not load: the kit model … did not load"). Steps wait for the start.
8. Real snapshot lacks `ready`, `players`, `map.exits`, `map.name`: **partly fixed**. The zone name and the exits now
   come from the zone file (served at `/content/worlds/<world>/zones/`), so they work against the real server. The
   mock no longer sends them. **Still open:** the real server sends no `ready` list. It also serves no hero files
   (`/content/heroes/` and `world.json` are outside its content guard). So the lobby cannot list heroes until the
   server adds `ready` (see below). This needs a change in game/, which is not my package.
9. Travel wording: **fixed**. A label with the way in brackets reads "Go down the old well? The whole party goes."
   Other labels read "Go to <label>? …". The `go` field is dropped.
10. Lobby at 1280x720, waiting line cleared: **fixed**. A short-window layout makes all 11 cards and the footer fit
    (recordings/ui/r2-lobby-1280.png). The waiting line is its own element (`#lobbyWait`).
11. Missing behaviour tests: **fixed**. New tests: audio, player, session, composer, mic, cutscene, turnbar,
    lobby, framing, steps (tests/js/fake-dom.mjs is a small DOM stand-in). The floor test now checks that every
    closed floor gives the same turn view as an open one.
12. The strip gave results away early: **fixed (decision)**. The strip reads `shown`. The turn bar and End turn
    stay on `latest` (contracts section 3). Seen: the strip changed 1 s after the roll card went, not before it.
13. Fallbacks: **fixed**. `speed` is `fight.speed` only (view.py sends it). `currentOf` is exported from turns.js
    and used by screen.js and seats.js. `exit.map` is dropped. The cutscene keeps titles by id, so a reconnect shows
    the title it saw. A page opened mid-cutscene has no title to show: the snapshot names the cutscene by id only.

## Decisions

- **A click on a foe in a fight always posts `/api/attack`**; the server answers. **Unmuted lines play as text
  until the first click**, so the screens stay in step.
- The turn bar's "Action used" follows `latest`, so it can change up to a second before the roll card shows.
  It is a control, not a result.

## For the server builders (fields the screen reads that docs/contracts.md does not list yet)

- Lobby snapshot: `ready: [{id, name, species, class, taken_by}]` (`taken_by` is the player's name or null). This is
  needed: without it the lobby shows no hero cards. `players: [{id, name, online, host}]` is optional ("At the
  table: …" and the guest's "<host> begins the game…").
- A line beat whose `by` is a hero id is shown as that player's own words (blue) and does not move the camera.

## Not done

- No dice tray throw, karaoke, replay controls, Esc menu, ready check, hands-free mic, or hover route preview.
- Not played against the real server: `game/table/table.py` does not exist yet. Only the mock was played.
- Checked on two local headless Chromes (`EYE_REMOTE` set to a missing file): the test machine has a stale art/kit.

## Exports

- `play/timeline.js` `createTimeline({play, done, cancel, limit}) -> {push, reset(seq), current(), waiting()}`,
  `LIMIT_MS`
- `play/session.js` `makeSession({me, states, player, heard, voice, subtitles, cutscene, log, lobby,
  speakerKind}) -> {hello(data), beat(data), timeline}`
- `play/player.js` `createPlayer({voice, subtitles, log, dice, cutscene, board, speakerKind}) -> {play, cancel,
  skip}`
- `play/states.js` `makeStates()`; `play/timing.js` `lineMs`, `soundFlags`, `ROLL_MS`, `TITLE_MS`, `VOICE_START_MS`;
  `play/audio.js` `makeVoice(audioEl, {muted, speed}) -> {playLine, skip, stop, muted, setMuted, unlocked, unlock}`
- `ui/turns.js` `turnView(state, meId)`, `currentOf(fight)`; `ui/turnbar.js` `makeTurnbar(...) -> {strip(view),
  bar(view)}`
- `ui/framing.js` `aimOf(beat, {isMine, kindOf}) -> null | {who, cell, ms, always}`, `turnAim(current, before)`
- `ui/board-steps.js` `makeSteps(ready, log) -> {run(step, capMs), settled()}`
- `ui/board-view.js` `makeBoardView(canvas, {onPick, isMine, kindOf, onFault, onZone}) -> {start, show, cue, frame,
  speaking, turn, settled, exits, items}`
- `ui/clicks.js` `clickIntent(state, seat, {cell, figure}, exits)`, `askFor(exit)`; `ui/cells.js` `cellOfName`,
  `exitsOfZone`
- `net/heard.js` `makeHeard(send, {later, tries})`; unchanged: ui/seats.js, ui/roll-text.js, play/keys.js, net/api.js

Tests: 119 node tests in 20 files (`tests/js/{audio,cells,clicks,composer,cutscene,framing,heard,keys,lobby,mic,
player,roll-text,seats,session,states,steps,timeline,timing,turnbar,turns}.test.mjs`).

## Difficulty (docs/SPEC.md 5a), the page side

- `web/js/ui/difficulty.js`: `makeDifficulty({root, post, meId, onRefuse}) -> {render(state)}` renders
  `state.difficulty` (`{level, levels: [{id, name, about}]}`) into a mount. `makeDifficultyNote(show)` gives
  `{hello, beat}` and shows "Difficulty: <Name>" once per `state` beat with `what: "difficulty"` whose seq is after
  the hello's. `difficultyName(block, level)` gives a level's name. Style in `web/css/difficulty.css`.
- Two mounts of the same module, both fed every `latest` state: `#lobbyDifficulty` (lobby, under `#heroes`, above
  the footer with Begin) and `#playDifficulty` (story drawer footer, above `#newGame`).
- Host: `.difficulty .levels button.level[data-level=<id>]`, one per level in the server's order; the chosen one
  has `aria-pressed="true"` and the classes `chosen gold` (the others `plain`). A click on another level posts
  `/api/difficulty {level}`; a click on the chosen one sends nothing. A refusal shows in `#lobbyNote` in the lobby
  and as a toast at the pointer in play. Anyone else: `.difficulty .line` "Difficulty: <Name>", no buttons. Both:
  `.difficulty .about`, the chosen level's line. No block (an old server): the mount is `hidden`.
- The buttons are made again only when the levels or the host change; a new level only moves the mark.
- The note is a calm toast (`toast(text, {calm: true})`), shown on receipt of the beat, not when the timeline plays
  it, so the host sees it at once even behind a long line. A hello records its seq and shows nothing.
- Tests: `tests/js/difficulty.test.mjs` (12).

## Difficulty, fixes after the two-screen critic and the code review (2026-11-15)

- `#lobbyDifficulty` is now the first child of the lobby's sticky footer (`.lobby-foot`), above the notes and Begin.
  At 1024x768 with 11 heroes it was under the footer until the host scrolled; now it shows at every size, and the
  third row of cards scrolls under the footer.
- In the lobby a top toast (the calm note "Difficulty: Easy") stands at the top right corner, not over the name and
  "At the table:" (`web/css/lobby.css`). In play it stays at the top middle.
- With the story drawer open (`body.log-open`) the roll card moves left of the drawer, and `#top` (zone title and
  round strip) stands between the party cards and the corner buttons; a long strip wraps (`web/css/log.css`).
  Below about 900px wide that band is narrow; the play screen is made for 1024 and up.
- `makeDifficulty` now takes an optional `onAccept()`, called when a change goes through; the lobby clears
  `#lobbyNote` with it. A level on its way is not sent again (a double click sent two commands, two beats, two
  notes). The `.levels` group has `aria-label="Difficulty"`; the mounts lost their `aria-label` (a plain div has no
  name).
- `web/js/ui/point.js` `pointOf(event, node)`: a keyboard click (detail 0, at 0,0) puts a note at the top middle of
  the button. Used by the difficulty refusal and by New game's question.
- `web/js/ui/turnbar.js`: a turn that leaves the bar (another's turn, no fight, a New game) forgets that End turn was
  pressed, so the same hero in the same round can end the turn again. Before, End turn was dead after New game.
- Tests: `tests/js/difficulty.test.mjs` (18), `tests/js/turnbar.test.mjs` (+2), `tests/js/new-game.test.mjs` (+1).

## The menus, the story selector and the game menu (docs/SPEC.md 5b), the page side (2026-11-15)

- **Which screen shows** is the page's view, `web/js/ui/views.js` `viewOf(state, {meId, entered, local})`:
  `boot`, `title`, `stories`, `name` (the host's own menu screens, `local`), `waiting` (a guest with no game
  chosen), `lobby`, `play`. The host sees his menu screens in a fresh tab in every phase; a tab that entered a
  lobby or a game stays there (`sessionStorage` `dm-entered`, `makeEntered`). A guest follows the phase.
  `body[data-phase]` is the server's phase, `body[data-view]` the view; the board is hidden unless the view is
  `play` (`web/css/base.css`), and it starts as soon as the phase is `play`, behind the title too.
- **Entered** is set by Continue, by a new game this tab made (`new` answered ok), by a new game started
  elsewhere while the tab is open (`state.game` changed and the phase is not `menu`), and by `?enter=1` (a
  scripted screen goes straight to the lobby or the game). The `menu` phase and the game menu's Main menu clear it.
- **Title** (`#titleScreen`, `#titleMenu .mm[data-entry]`): Continue (a lobby or a game in play; its sub line names
  the story), New Adventure, Multiplayer, Settings. Up and Down move the mark (`.mm.on`, round the list), Enter
  chooses, Esc goes back one screen. Settings opens the panel's `sound` tab.
- **Choose your story** (`#storiesScreen`, `#storyCards .story-card`): cover, tone, name, overview, "Play this
  story" (`button.gold`). New Adventure sends `new {campaign, mode: "solo"}`, Multiplayer `mode: "multiplayer"`;
  Multiplayer with no name asks it first (`#nameForm`, `#nameAsk`; sends `name`). Over a game in play it asks
  "This ends the game in play for everybody." (`confirm.js`); a refusal is a toast at the button.
- **Waiting** (`#waitingScreen`): "<Host> is choosing a story." and a Settings button (a guest sees Sound and Keys).
- **Gather your party** (the lobby, `web/js/ui/lobby.js`): the story's name (`#lobbyStory`), Back for the host
  (`#lobbyBack`, sends `menu`), the menu button (`#lobbyMenu`), and in a multiplayer lobby the host's "Invite
  friends" box (`#lobbyInvite`, `web/js/ui/invite.js`): one `.invite-row` an address of `invite` (url, lan, here)
  with Copy, and the plain line `.invite-how` when there is no url and no lan. In a solo game a guest has no Take
  and reads "This is <Host>'s solo game. You can watch." The old "Second player on this computer?" line is gone:
  `invite.here` says it in the box. The difficulty mount `#lobbyDifficulty` is as it was.
- **The game menu** (`#gamemenu`, `#gameMenuList`, `web/js/ui/game-menu.js`): Esc (no settings panel or question
  open, the composer not typed in; Esc closes the story drawer first) or `#menuBtn` (the play corner, third
  button) / `#lobbyMenu`. Resume; Settings (`settings.open("sound")`); Key bindings (`settings.open("keys")`);
  Sound: on / off (the mute button's own click, so both agree); Main menu (the host's only: the tab goes to the
  title, the game stays on the server; "Your game is saved."). While it is open, and on the menu screens, no key
  reaches the board or the play keys (`web/js/ui/menu-keys.js`, one capture listener on the window).
- **The story drawer** holds the story only: New game (`web/js/ui/new-game.js`, deleted) and `#playDifficulty`
  left it.
- **The settings panel** (another builder's, `web/js/ui/settings/index.js`) is made once in `main.js` with
  `{root: #settings, post, get: getJson, latest: () => states.latest, isHost: () => bool, voice, toast}` and fed
  `settings.render(state)` on every latest state. `#settings` must stand above `#menus` (z-index 12) and
  `#gamemenu` (18).
- **Wiring**: `web/js/ui/page-menus.js` `makePageMenus({states, me, post, settings, voice, log, refresh})` makes
  the menus, the game menu and their keys; `play/screen.js` `makeScreen({parts, meId, viewOf})` shows the section
  of the view. Style: `web/css/menus.css`.
- Tests: `tests/js/views.test.mjs`, `menus.test.mjs`, `invite.test.mjs`, `game-menu.test.mjs`,
  `page-wiring.test.mjs`, and new cases in `lobby.test.mjs` and `screen-order.test.mjs`.

## Menus fixes after the two-screen critic (2026-11-15)

- The corner sound button (`web/js/ui/hud.js` wireSound) now listens to `voice.onMuted`, so Settings > Sound
  On/Off repaints it at once; its own click no longer paints by hand (setMuted tells every listener).
- A menu list's mark follows the focus (`web/js/ui/menu-list.js`: a focus listener on each entry), and Tab /
  Shift+Tab move the mark like Down / Up on the title and in the open game menu (`views.js` menuKey takes
  `shift`; `menu-keys.js` passes `event.shiftKey`). Tab is no longer only swallowed, so the browser does not move
  the focus ring away from the marked entry, and Enter, Space and a click all choose the same entry. On "Choose
  your story" Tab still moves among the card buttons as the browser does.
- "Play this story" enters the tab only when the snapshot already shows the new game (`menus.js` makePlay). An
  answer that comes before the new state's beat leaves the story cards up; `follow()` enters the tab when the beat
  comes. Before, the old snapshot repainted for a moment: the old game's play screen, or the title.
- Tests: tests/js/hud-sound.test.mjs, menu-focus.test.mjs, menus-new-game.test.mjs; the "Play this story" test in
  menus.test.mjs now shows the new game's beat before it expects the tab to have entered.

## The title as the old game had it (2026-11-15)

- **Name**: "The AI of Sauron" on the title (`#titleScreen .brand`: the kicker "Trained on every tale ever told", the
  title with a small "The", the ornament, the tag "…and it still forgets your character's name."), on the guest's
  waiting screen, in the page's `<title>`, in README.md and CLAUDE.md.
- **Backdrop** (`#menubg` in index.html: two layers `#kbA` `#kbB`, a shade, the embers canvas; `web/css/title.css`):
  `web/js/ui/menu-art.js` `artOf(view)`: `eye-3.jpg` on the title and the waiting screen, `harbor.jpg` on the story
  selector, `gate.jpg` on the name question and the lobby; none in play. The two layers crossfade (1.4 s) and drift
  (48 s), sharp on the title, soft (`#menubg.soft`) elsewhere. A picture that does not load is `hud.fault`.
  `#menubg` has z-index 3: over the board's plate layer (2), under the lobby (10) and the menus (12). `#menus` and
  `#lobby` lost their own opaque backgrounds (the cutscene cover behind the menus is gone).
- **Embers**: `web/js/ui/embers.js` `makeEmbers(canvas)`: 70 sparks; `run(false)` cancels the frame loop.
- **Music**: `web/js/play/music.js` `makeMusic(audio, {never, soundOn, onFault})` on `<audio id="music">`:
  `/music/title/title-theme.mp3`, looped, wanted on the views `title`, `stories`, `name`, `waiting`, `lobby`; a
  refused `play()` waits for the first pointerdown or keydown (`unlock`); leaving for play fades it out over 3 s
  and pauses it; Main menu brings it back. `never` = `?mute=1` (`neverFrom`): it never calls `play()`. Sound off
  (`voice.onMuted`) pauses it at once. Volume: localStorage `"music-volume"`, 0.18 at first.
- **Wiring**: `web/js/ui/backdrop.js` `makeBackdrop({art, embers, music})`; `play/screen.js` `makeScreen` takes
  `onView(view)` and calls it at every render. `dm.music()` (play/probe.js) gives the music's state for a scripted
  check: `{wanted, soundOn, never, paused, volume, src}`.
- Tests: `tests/js/music.test.mjs`, `menu-art.test.mjs`, `embers.test.mjs`, `backdrop.test.mjs`,
  `settings-music.test.mjs`, `page-wiring.test.mjs` (+2), `menu-looks.test.mjs`.

## Seen on screen (menu playtest, 2026-11-15)

Two muted headless screens on the test machine (host 9395, guest 9396), run `recordings/menu/t1/` (shots in `s/`), 1440x900
and the key screens at 1024x768. Played: the title (keys, Settings, every tab), a key and the speech speed kept over
a reload and "Back to the defaults", New Adventure (solo: the host took two heroes, the guest read why not), Back,
Begin, the walk to Well Lane, the pie fight (a rebound key moved the map, the "end my turn" key ended Nina's turn,
the game menu by Esc and by its button, Hard read "vs AC 14" on Nib, Story again, Key bindings, Sound on and off with
the corner button, Main menu, Continue), Multiplayer over the game in play (asked first; name question; invite box;
the guest took Nina; both screens played the opening), the DM tab, and two server restarts (in play: Continue; in a
lobby: no Continue).

Fixed after seeing it (each with a test that failed first):
- The board's name plates stood over the title after Main menu (the menus had become see-through): `base.css` hides
  `.fig-layer` off play and `#menubg` covers it (`menu-looks.test.mjs`).
- Back on the title over a game in play the mark stayed on New Adventure under the new Continue, so Enter began a
  new story: a new first entry takes the mark (`menu-list.js`, `menu-focus.test.mjs`).
- A guest watching a solo game saw a black board: the zone opened on "my hero" and a watcher has none. It opens on
  the first hero at the table (`framing.js openingCell`, `board-view.js`, `framing.test.mjs`).
- "This is The host's solo game." with an unnamed host: "the host" in mid-sentence (`lobby.js`, `lobby.test.mjs`).
- The lobby's "Your name" stayed empty after the name question: an empty field shows my name from the snapshot
  (`lobby.js`, `lobby.test.mjs`).
- A server restart forgot the host's name: the page keeps a name it gave (localStorage "name") and gives it again
  at boot when the server has none (`net/me.js` `keepName`, `nameToSend`; `main.js` `postName`; `me.test.mjs`).
- Copy in "Invite friends" said "Select and copy it" in a window without focus: it now selects the address and
  copies the selection; only when that fails too does it say so (`invite.js`, `invite.test.mjs`). In the headless
  screen (no real click) it still says "Select and copy it", with the address selected.
- The story card was a tall narrow column with "Play this story" below the fold: the cover now stands beside the
  words (a column below 720px wide); the name question is one column in the middle; the menus and the lobby have
  the game's dark and gold scroll bar; the lobby's footer reaches both edges with a solid top line, so no card's
  name lies half under it (`menus.css`, `lobby.css`, `menu-looks.test.mjs`).

Left as it is:
- An open page that only reconnects (no reload) after a server restart does not give its name again; a reload does.
- Settings opened from the game menu closes back to the game, not to the game menu.
- Over the board the settings panel is the left sheet: it covers the party cards and the start of the round strip
  while open (never the roll card: measured at 1024x768 with a roll held).

## Seen on screen (menu critic, fixes, 2026-11-15)

Run `recordings/menu/f1/` (shots in `s/`), two muted screens on the test machine, 1440x900 (the confirm at 1600x857, the
window's own size, so the box stands where it was placed: R31). Each fix has a test that failed first.
- A new game in the same zone opened on the old game's camera (the critic's `c1/s/22-multi-open-*.png`): no zone
  loaded, so nothing framed the heroes. `framing.js makeOpening` frames the heroes once a game; `board-view.js`
  runs it after each sync (`framing.test.mjs`). Seen: the host's camera panned to y 18.5 in the lobby, Begin, and
  at the first narration line (seq 48, "In the Dappled Downs ...") `dm.view().y` was 10.5 on both screens
  (`07-second-multi-first-line-host.png`, `-guest.png`).
- "Choose your story" heard no Enter, and Tab never reached its button: the stories take Up, Down, Tab and Enter
  like the title (`views.js menuKey`); the first "Play this story" has the focus and a gold ring when the screen
  opens, Down reaches Back (`stories.js`, `menus.js`, `menus.css`; `menus-stories-keys.test.mjs`). Seen: Enter on
  the title, Enter again, and the solo lobby opened (`03-stories-focus.png`).
- "This ends the game in play for everybody." covered "Play this story": a question from a button stands under it,
  or above it with no room below (`confirm.js placeOf`, `menus.js boxOf`; `confirm-place.test.mjs`). Seen: button
  521..560 px, the box 574..669 px (`04-multi-confirm-1600.png`).
- A guest who joined a multiplayer lobby was never asked a name and showed as "someone": a nameless guest of a
  multiplayer lobby gets the name field with a gold edge, "Type your name" and the focus (once), and the footer line
  "Type your name, so the table knows who you are." (`lobby.js`, `lobby.css`; `lobby-name-ask.test.mjs`). Decision:
  not a screen of its own: the owner's watcher page (R18) is a guest too and must not be stopped by a question.
  Seen: `05-lobby-name-ask-guest.png`; after the name, "At the table: Roman (host), Nina".
