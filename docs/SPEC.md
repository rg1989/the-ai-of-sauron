# The AI Dungeon Master: the spec

A voiced, multiplayer, 3D game master. Players speak or type what their hero does. An LLM runs the story, the
people and the fights. The world is a 3D diorama board. Rules follow D&D SRD 5.2.1, lightly. The long goal is a game
like Baldur's Gate: one world made of acts, heroes who carry over and grow, gear with its own stats and looks.

This file is the design. `docs/contracts.md` has the exact JSON shapes and `docs/integration.md` how the table,
the director and the DM turn join the parts. Read this first.

## 1. Three rules the design exists to keep

1. **The game state is the only truth.** The DM (the LLM) changes the world only through actions that code checks
   against the state. Before every reply it is told exactly what is on the board. A reply that names a person, a
   creature or a thing the board cannot show is refused and repaired before anyone hears it.
2. **3D only.** A figure is always its 3D model. There is no 2D card, medal, portrait body or stand-in. A missing
   model, prop, set or voice is an error when the content loads, never a silent fallback.
3. **Multiplayer first.** The server owns all state. Every screen renders the same snapshot. Every seat has an
   owner. One screen with several heroes is the same code with one owner for several seats.

## 2. The parts and how one reply flows

```
browser                                  server (one process, one table)
  ui/composer  -- POST /api/say -->        table/commands.py  (owner check, floor check, pass words)
                                           dm/turn.py         (prompt -> brain -> reply -> check -> repair)
                                           dm/acts.py         (each action checked and applied to a copy)
                                           dm/lint.py         (narration against the board)
                                           table/commit.py    (copy becomes the state, v+1, beats out)
  net/stream  <-- SSE beats + state --     voice/speaker.py   (Kokoro, one worker, in order)
  play/timeline plays beats one by one: a line (voice + subtitle + speaker ring), a roll, a cue on the board
```

- The server is Python 3.13, stdlib HTTP (`ThreadingHTTPServer`) and Server-Sent Events. One `Table` object holds
  the state behind **one lock**. A command takes the lock, checks, changes, commits and lets go. Nothing slow
  (LLM, voice, disk reads) happens under the lock. A DM turn runs in a worker thread: it reads a copy, asks the
  brain without the lock, then takes the lock to apply and commit. While it runs the floor is `busy`.
- The browser is plain ES modules and three.js r187 (vendored), no build step.
- Kept from the old stack because it worked: uv, no web framework, ES modules, three.js, Kokoro, Parakeet, GLM over
  Z.AI's Anthropic-compatible endpoint. New: the brain answers with **one JSON object** (the reply of `docs/contracts.md` section 5; measured
  faster than a forced tool call, about 4.5 s against 7.3 s), checked against its schema and mended when a quote or
  comma is broken, not free text lines.

## 3. Content: world, acts, zones, catalogues

```
content/
  worlds/<world>/world.json         the world: name, acts in order, people who belong to the world
  worlds/<world>/acts/<act>.json    one campaign = one act: story, quests, cutscenes, who is placed where, which
                                    zones it opens and when, the house rules for the DM
  worlds/<world>/zones/<zone>.json  one map: grid, tiles, doors, exits, named objects, the 3D diorama block
  catalog/figures.json              every 3D figure model: file, facing, height, clips, hand/head bones, looks
  catalog/kinds.json                creature kinds (SRD numbers) the DM may spawn: kobold, ...; each names its worlds
  catalog/items.json                base items: slot, stats, how it is used (its fighting style), default skin;
                                    one story's things name their worlds
  catalog/skins.json                how an item looks: a model from the kit, or built in code, grip and size
  catalog/voices.json               the narrator and each character's Kokoro voice (ElevenLabs later)
  rules/*.json                      SRD 5.2.1 data: species, classes, backgrounds, feats (ported)
  kit/                              scenery: sets, recipes, model catalogues (ported from the old web/kit)
art/, music/, data/kokoro/          git-ignored assets copied from the old project, each pack with its licence
```

- **A world is a series of acts** (like Baldur's Gate). Each act is one campaign of the story selector, and its id
  is the campaign's id, unique over all worlds; every world folder with a `world.json` is loaded, and a new world
  needs no code change (`game/content/library.py`). The catalogues, rules, kit and heroes are shared by every
  world, but a creature kind or an item may name the `worlds` it belongs to: a campaign knows, offers and spawns only
  its own world's kinds, and knows and gives only its own world's items (one with no `worlds` belongs to every
  world: the heroes' weapons and gear are shared); an act's ready heroes are its own. An act lists its zones, each with when it opens
  (`"start"` or a condition such as a quest done). An exit to a zone that is not open says why and does not open.
  Travel between open zones uses the zone's exits. The first world is the Dappled Downs; its first act is The Runaway
  Bestiary, ported from the old `worlds/runaway-bestiary.json` with every promise the board cannot keep fixed.
- **Every character the act places is data the board can show**: who, kind, model, cell, side, what each hand
  holds, what is worn, what the model itself shows (`looks`, written by looking at the model), its voice, its
  three ways out (beat, befriend, trick), where it flees to. A prop in a hand is an item from the catalogue with a
  skin. Text in personas never names a visible thing that is not in `holds`, `wears` or `looks`. A person the act
  `spared` ("He does not move, and your blow finds only cold air.") cannot be harmed by anyone: every blow, shove,
  steal and harmful spell at them is refused with that sentence, and they never join a fight; their side stays the
  story's.
- **Doors.** A door's `lock` is today's DC (shut for good: nothing in play opens it) or a story lock
  `{"key": "<item>" | null}` with the people who keep it (`kept_by`): the key's bearer walks through it, or the DM
  unlocks it when a keeper stands near; it then stays open for good (the state keeps it).
- **Items and skins.** An item is the numbers and the rules (slot, damage, properties, `use`: staff, blade,
  dagger, bow, thrown, shield, food...). A skin is the look (a kit model or a code-built shape, grip, length, which
  hand). An owned item is `{item, skin}`. The item's `use` picks the attack move and the clip; the skin picks the
  mesh. A new skin never changes the numbers; a new item can reuse any skin.
- **The check** (`game/content/check.py`, run on every campaign at server start and in the tests): every model,
  set, prop and voice file exists; every placed character's kind, items and skins exist; every cutscene speaker
  stands on the board when it plays; exits link both ways; every place the act names is walkable to; no text
  promises a visible thing that no data holds. Any problem stops the server with a list, each line naming its
  campaign.

## 4. The state

One tree of plain dataclasses (`game/state/`), saved whole as JSON after every commit (`saves/<game>.json`).

- **Game**: `v` (the version, +1 per commit), `phase` (`lobby` or `play`), `world`, `act`, `zones_open`, `zone`
  (the one zone the party is on), `seats`, `figures`, `ground`, `fight`, `cutscene`, `floor`, `pages`, `played`
  (cutscenes), `quests`, `flags`, `bested_by` (the foes that beat the party in their last fight; not in the
  snapshot), `log` (recent lines).
- **Seat**: `id`, `hero` (a figure id), `owner` (a player id). A player may own several seats.
- **Figure**: `id`, `name`, `kind`, `model`, `zone`, `cell`, `facing`, `side` (hero, friend, foe, neutral), `hp`,
  `max_hp`, `ac`, `speed`, `attacks`, `holds` (`right`, `left`), `wears` (`head`, `back`, ...), `looks`, `status`
  (`here`, `caught`, `gone`), `posted` (stays at its post), `follows` (`party` for the companion or a hired guide),
  `voice`, `seat` (heroes). Figures in other zones keep their own `zone`.
- **Ground item**: `id`, `item`, `skin`, `zone`, `cell`. What drops lies here and can be picked up.
- **Fight**: `round`, `order` (figure ids), `at` (index), `action_used`, `move_left`, `end_pending`.
- **Hero sheets live apart from the game**: `saves/heroes/<hero>.json` holds the character (species, class, level,
  xp, abilities, skills, inventory, equipment with skins). A game copies the sheets in at Begin and writes them back
  when an act ends. So a hero can go from act to act and grow. Level-ups, ability trees and gear swaps are built on
  this sheet later; the slice uses level-1 sheets frozen from the 11 ready heroes.

A **snapshot** is the public JSON of the Game (no DM-only secrets), the same for every screen. Each screen knows
its player id (`/api/me`) and finds its own seats in the snapshot.

## 5. Multiplayer, the floor and turns

- **Identity** (ported from the old `lobby.identify`): behind the hub, the gate's `X-Gate-Key` /
  `X-Gate-User-Id` / `X-Gate-User-Name` headers; on this Mac, a browser client id from localStorage sent as
  `X-Client`. Two seats on one Mac: `localhost:8800` and `guest.localhost:8800` (both secure, so both can use the
  mic). No cookies (the gate strips them). The server binds 127.0.0.1 and runs on Linux.
- **Seats**: the first player in is the host. Players take heroes in the lobby. The host begins when every owned
  seat is online. A seat whose owner is away for 10 s may be played by the host, and the snapshot says so.
- **The floor** is in the snapshot: open, or closed with a reason (the DM is thinking, a cutscene plays, it is
  Gorp's turn, waiting for Nina's screen). It stays closed after a reply until every online owner's screen has
  played the reply's last beat (`POST /api/heard`), or 30 s past the reply's voiced length. So both screens show the
  same moment when the floor opens. A message while the floor is closed is refused with the reason; the draft stays.
- **Outside a fight nobody has turns.** No screen shows a turn, a ring for "now" or an End turn button. Anyone may
  walk, talk or act; the DM answers one message at a time.
- **In a fight** the server holds `fight`. On a hero's turn only that hero's owner may act. An action the DM
  resolved (an attack, a spell, or a talk, trick or interaction that does something) uses the action; movement left
  stays usable. When both are spent the turn ends by itself. **End turn is on screen all the time on my turn** and
  works at once, even before I have done anything; pressed while the DM is answering, it ends the turn right after.
  Saying or typing "I pass", "I skip my turn", "I'm done", "end turn" (and the other phrasings in
  `game/table/passing.py`) ends it too: code checks for these words before the DM sees the message. The DM can also
  end a turn with an `end_turn` action.
- **A hero at 0 HP is down**, knocked silly, until healed or until the fight ends. In a fight the party won, whoever
  went down comes round at 1 HP. A beaten party (no hero left standing) lay there a while: its heroes come round at
  half their health, rounded up (`game/rules/fight.py` `finish`), so the foes' next blow does not put them straight
  down again. Each one gets up on the board with a green "+N" (the `rise` cue). The foes that beat it are kept
  (`Game.bested_by`): the next fight against any of them is a rematch in which the heroes act first.
- **Creatures take their turns by code** (`game/rules/tactics.py`): flee if their rule says so, else attack a hero
  in reach (pack tactics: a hero beside a friend), else walk toward the nearest hero. The dice are code. The DM then
  narrates that result in one short line, and may only add talk. All screens see the same turn change in the same
  snapshot. A friend who follows the party and has attacks of its own (a person after `join_party`) is in the order
  on the party's side and takes its turn by the same code, going for the foes; the foes may go for it; it is down at
  0 HP and comes round when the fight ends; the party is beaten when no hero stands (`game/rules/allies.py`). A
  creature that lets go of its weapon strikes bare-handed (`game/rules/disarm.py`).
- **A peaceful line is no blow** (`game/dm/declares.py`): an attack word after a negation or a refusal in its own
  clause ("I will not strike"), an idiom ("strike a bargain") and a weapon only named or lowered, sheathed, dropped,
  held or pointed declare nothing; a weapon aimed with a preposition ("dagger into her heart") or an attack word does.

## 5a. Difficulty

The owner, 2026-11-15: "Can we create a difficulty selector that we could adjust?" and, on how to make a fight
easier: "lower the amount of the roll value we need in order to successfully hit, while increasing the size of the
same value for the enemies who attack us". So one setting for the whole table, kept in the state:

- **Levels**, in order: `story`, `easy`, `standard`, `hard` (names "Story", "Easy", "Standard", "Hard"). Each is one
  number added to every foe's to-hit bonus and to every foe's AC at the moment of a roll: story -5, easy -2,
  standard 0, hard +2. Nothing else changes: not the dice, not damage, not health, not the heroes.
- **Content holds the numbers as written** (the book's). Nib and Gorp are plain kobolds again (AC 12, claws +2); at
  `story` they are exactly the AC 7, claws -3 that the count of 2026-11-15 arrived at.
- **State:** `Game.difficulty` (a level id). A server with no save starts at `story`; New game keeps the table's
  level; a saved lobby that takes today's content keeps its level. A save from before the setting loads as `story`
  when it is a lobby and as `standard` when it is a game in play: a game in play keeps the numbers its figures
  began with, so it goes on exactly as it was (press New game once for the levels to mean what they say). The
  model's own default is `standard`, so rules tests with made-up boards keep their numbers.
- **Who and when:** the host, at any time: in the lobby and in play, also during a fight; it holds from the next
  roll. `POST /api/difficulty {level}`; anyone else is refused. Every screen shows the level; a change is one
  `state` beat (`what: "difficulty"`) and a calm note on every screen ("Difficulty: Easy"). The DM tells nothing.
- **Truth on screen:** a roll shows the numbers it was made with (the bonus and the AC after the level), and a
  figure's `ac` in the snapshot is the AC a hero's roll must reach now.
- **Where it shows:** in the lobby under the heroes, four buttons with the chosen one marked and one line of what it
  means; in play at the foot of the story drawer, beside New game. Players who are not the host see the level, not
  the buttons.
- **Every foe:** the level reaches every hostile creature of the act, not only the pie thieves. Only the pie
  fight is counted so far; count a new fight at every level when its zone is built.
- **Counting:** `.venv/bin/python -m tools.odds --difficulty <level>` (`--all-levels` for the table in
  `docs/notes/rules-and-state.md`). Roman and Nina, simply attacking, win the first fight about 100, 99, 96 and 89
  times in 100 at story, easy, standard and hard, and a rematch after a loss about 99, 93, 84 and 70 times.

## 5b. The menu, the story selector, starting a game, and the settings

The owner, 2026-11-15, after playing: "settings are not available. They should be available through a main menu,
which is also missing. Main menu selection of campaign, which should only have one, but still it should be through
a campaign selector. Difficulties here. I should be able to also select through the settings which voice, which
brain we're using ... and be able to configure all of that ... the keyboard key bindings ... I should be able to
create a multiplayer game ... the game starts from a character selector immediately. And the moment I take a
character, I can begin, and that starts the game, which is not what I intended. The audios should also be optionally
eleven labs or other providers." And: "use GLM for now, but allow also to configure through the interface other
providers. Basically support all the major ones." It follows the old project's menus, which he is used to.

**Phases and modes (state).** `phase` is `menu` (no game chosen), `lobby` or `play`. `Game.mode` is `solo` or
`multiplayer`. A server with no game in play starts in `menu`; only a game in play is continued from a save (a
saved lobby loads as `menu`, keeping the difficulty). In `menu` the snapshot has no figures.

- `POST /api/new {campaign, mode}` (host only): a fresh lobby of that campaign in that mode (from `menu`, a lobby
  or a game in play; it keeps the table's difficulty); the table plays with that campaign's content from then on.
  A saved game in play goes on with its own campaign's content; a save of a campaign the content no longer has is
  set aside (`current.unknown-<time>.json`), the log says so, and the server starts in `menu`. `POST /api/menu {}`
  (host only, in a lobby): back to `menu`.
- Solo: only the host takes heroes (anyone else is told it is a solo game and watches). Multiplayer: anyone at the
  table takes a hero, as today. Begin is the host's, as today.
- The snapshot gains `mode`, `campaign` (`{id, name}` or null), `campaigns` (in `menu` and `lobby`: `[{id, name,
  tone, overview, cover}]`, `cover` a URL under `/art/`; one card for each act of each world, in order) and, in
  a multiplayer lobby, `invite`: `{url, lan, here}`: the hub address (`DM_PUBLIC_URL`), the same-Wi-Fi address
  (only when `DM_HOST` listens beyond this Mac; `make play-lan` starts it so), and the second-window address on
  this Mac (`http://guest.localhost:<port>`); each null when it does not apply. Exactly as the old project did:
  the server never opens itself to the network on its own.

**The screens (page).** The host (this Mac, or the hub's host) sees the title first in a fresh tab; a tab that has
entered a lobby or a game stays there on reload (`sessionStorage`). A guest never sees the title: with no game
chosen the guest's page says the host is choosing a story.

- **Title:** the game's name, "The AI of Sauron" (the owner, 2026-11-15: "The name of the game should be like it
  was for the other game ... the AI of Sauron"), with the old game's kicker and tag, and, in this order: "Continue"
  (only with a game in play), "New Adventure" ("Choose a story"), "Multiplayer" ("Friends join from their own
  computer"), "Settings". Up and Down move, Enter chooses, Esc goes back one screen.
- **Backdrop and music** ("The backdrop had a nice effect, and ... we had a very cool background music and image
  previously"): the old game's title pictures (`art/title/`) behind the title and the menu screens, crossfading
  with a slow drift, sharp on the title and soft elsewhere, with embers rising over them; the old title theme
  (`music/title/title-theme.mp3`) plays on those screens from the first click or key, fades out when the game
  begins and returns on the title. Its volume is a setting of this browser; sound off and `?mute=1` silence it.
- **Choose your story:** one card a campaign: its cover (every act names one: the content check), tone, name,
  overview and "Play this story" (a mature act's card also says "A story for adults: desire, nudity and sex are part
  of it.", section 5d). New Adventure makes a solo game; Multiplayer asks the player's name when there is none, then makes a multiplayer game. Starting
  one while a game is in play asks first ("This ends the game in play for everybody.").
- **Gather your party** (the lobby): the heroes as today, the difficulty, Begin, and "Back" (the host: to the
  title); in a mature act also its notice with each player's own agreement and who has agreed, and the scenes'
  level under the difficulty (section 5d). In multiplayer an "Invite friends" box with the addresses of `invite`, each with Copy, and one plain
  line of how to let a second computer in when there is none.
- **The game menu** (Esc, or the menu button at the top right, in a lobby and in play): "Resume", "Settings", "Key
  bindings", "Sound: on / off", and for the host "Leave game" ("To the main menu. Your game is saved."). The story drawer holds the
  story only: at its top the quests the party knows (the old game's quest book: a pinned notice a quest, its name
  and summary, the done ones stamped "Done" below the open ones; a hidden quest only once it opens), then the lines.
  New game and the difficulty leave it (New Adventure and Settings have them). A quest opened or done brings a calm
  note on every screen, "New quest: <name>" or "Quest done: <name>", once the reply it came in has finished playing
  on that screen (never over the DM's line about the deed); a newly pinned quest makes the drawer's button glow
  quietly until the drawer is opened (the old game's quest book).
- **Pause** (the owner, 2026-11-18: "when I click escape and the menu opens, the game should pause, speech should
  pause, everything should pause"; asked who pauses in a game of two: "Everyone's game"). In play, while any
  player has the game menu open (or the settings opened from it), the whole table is paused: on every screen the
  voice stops mid-word and goes on from there, no next beat plays, every timer of a beat stands still (a line's
  time, a roll card, a board step, the beat queue's last-resort limit), the figures, their walks and effects freeze,
  and music and sounds pause. The camera still moves. The other screens show a plain "Paused: Roman opened the
  menu" over the board; the host's screen has "Resume for everyone" there. The game goes on when the last one
  closes the menu, when the host resumes for everyone, or when a pausing player's screen goes away (presence). On
  the server nothing a player sends happens while paused (refused with the reason, the draft kept), a reply or a
  creature turn already being worked out still arrives but waits on the screens, and the floor's wait for screens
  does not count paused time. The host may still start a new game (from the title, after Leave game), which ends the
  pause. A lobby is never paused.
- **The game menu's look** (the owner, 2026-11-18: "the buttons are large and mostly empty and dark. Adding some
  visuals would be great", "decorate the menu with a frame, some sort of ancient hieroglyphic or ancient scroll-like
  type"). The box wears a painted bronze frame with a band of runes, gilded corners and a crest, and each entry has
  a painted emblem at its right: an arrow in a wreath (Resume), a campfire (Short rest), a moon over a tent (Long
  rest), a cogwheel (Settings), a key (Key bindings), a horn (Sound), an open door (Leave game). Two Gemini
  paintings (`docs/spend.md` "menu art"), cut by `tools/cut_menu_art.py` into `web/img/menu/`; the styles are
  `web/css/game-menu.css`. On a low screen the entries stand closer so the framed box still fits.
- **Interface sounds** (the owner, 2026-11-18: "we do not have any proper effects on opening a menu, clicking
  escape, selecting an option from the menu. I need to have a feedback by adding some sort of clicking or
  interaction sounds. Same within the game itself"). The old game's own, made in the browser with no sound file
  (`web/js/play/sfx.js`, `sfx-recipes.js`): every button clicks; a menu entry ticks under the pointer and the arrow
  keys; the game menu opens and closes with a breath; Back and Close close; a settings tab turns a page; "Play this
  story" and a confirm's Go chime; Begin has its drum and brass; a click on the board that asks for something (a
  walk, a blow, a thing, a word) rings two small bells. This screen's own: they play while the table is paused and
  never on another screen. Sound off, `?mute=1` and the effects volume silence them.
- **Leave game** (the owner, 2026-11-18: "I continued hearing the dialogue in game, which I just seemingly left.
  This should have stopped. The game stops when I leave to the main menu"). While the host's screen shows the title
  (or another menu screen) over a game in play, the table stays paused as above: no voice, no next beat. "Continue"
  on the title lets the game go on from where it stood, mid-word.

**Settings** (one panel with tabs, opened from the title, the lobby and the game menu). A guest sees Sound, Game (the
table's levels as lines, read only) and Keys.

**Usage** (a Settings tab, the host's only; the owner, 2026-11-18: "a way for me to see how much we have left in
terms of prepaid tokens on 11 Labs for the audio. How much we have left out of the quota for the decision model ...
and how much ... on Gemini ... I want it to be visible to me in the settings. Of course, no keys should be visible").
One row a service (between Voices and Keys in the tab row), a bar of the share used where there is a limit (red
when under a fifth is left), its numbers in plain words and when it resets, read fresh each time the tab opens and
by its Refresh button; never a key, never part of one. A guest never sees the tab (GET /api/usage: 403):
- **Decisions** (Cloudflare Clef): neurons used today of the game's 9,000 cap (the free allowance is 10,000), from
  the game's own count (docs/decisions.md section 1), and the reset time (00:00 UTC) in the screen's own time.
- **Voices** (ElevenLabs): characters left of the plan's limit this period and when it resets, read from
  ElevenLabs' subscription endpoint with the stored key (a free read; kept for 60 s). No key: "No ElevenLabs key is
  set."; a key without the read permission or no answer: says so plainly.
- **Gemini** (the DM's brain, when chosen): Google gives no balance to an API key, so the game counts the tokens of
  every Gemini call it makes and shows an estimated spend today and this month (prices in code, dated), marked
  "counted by the game", with a link to Google's own usage page for the real figure. No bar: there is no limit
  to measure against. Every Gemini answer is counted, the DM's and Settings' Test, also one that does not parse.

- **Sound** (this browser, `localStorage`): voices volume, music volume, effects volume, speech speed (1x, 1.25x,
  1.5x, 2x), sound on or off.
- **Game** (the table's state; the host chooses, every other player reads each level as a line, so a guest in play
  sees the levels here): the difficulty (section 5a) and, in a mature act, its scenes (section 5d). Its lead line
  names the settings shown and when each holds (the next roll; the DM's next answer).
- **DM** (the host; the server, `data/settings.json`): the brain. Providers: GLM (Z.AI), Claude (Anthropic),
  OpenAI, Gemini, and Custom (any OpenAI-compatible address: Ollama, LM Studio, OpenRouter). Each has a model (a
  default that can be typed over), an API key (from the environment, or typed here) and, for Custom, its address.
  A key that is set shows as its first four and last four characters with where it comes from ("sk-t…6789, typed
  here"), in the list and beside the key field, so the host can tell which key it is (the owner, 2026-11-16: "I
  want to be able to know that I have a key set for a certain provider ... a masked key with just the few of the
  beginning and last values"); a key shorter than twelve characters shows only dots; one that is not set reads
  "not set". The key field itself is never filled. A provider without a key reads "not set up" and cannot be chosen.
  "Test" asks it one small question and says "Works" with the time, or why not. The choice holds from the DM's
  next answer. GLM is the default.
- **Voices** (the host; the server): the engine: Kokoro (free, on this Mac), ElevenLabs (paid, needs a key), or
  Off (text only). "Test" voices one short line. The choice holds from the next line; every character keeps a
  voice of its own on each engine (`content/catalog/voices.json`).
- **Keys** (this browser, `localStorage`): every key of the game with "Press a key..." to change it and "Back to
  the defaults"; two actions on one key swap. Move the map (W A S D), turn the board (Q E), skip the line (N), hold
  to talk (V), end my turn (none at first). Esc and Enter are fixed. The mouse controls are listed below them.

**Keys and secrets.** An API key typed into the settings goes to the server over the host's own connection, is
kept in `data/settings.json` (git-ignored) and is never sent whole to any page: the host's page gets only its mask
(`game/settings.py` `mask`), a guest's nothing; the environment's key is used when none was typed. Only the host may read or change the DM and Voices settings.

**The seams between the parts** (so they can be built side by side):

- `game/server/http.py serve(...)` takes `settings=None`: an object with `view(player) -> dict`, `change(player,
  args) -> dict` and `test(player, args) -> dict` (each may raise `Refused`). Routes: `GET /api/settings`, `POST
  /api/settings`, `POST /api/settings_test`. The object is `game/settings_api.py SettingsApi`, made in
  `game/__main__.py` with the settings store (`game/settings.py`, its path injectable), the brain and the voice
  engine. The table is given `ChosenBrain` (`game/dm/chosen.py`: `reply(system, user)` goes to the provider chosen
  now) and the speaker `ChosenEngine` (`game/voice/chosen.py`: `warm()`, `synth(text, mood, spec)`).
- `GET /api/settings` answers `{"host": bool, "brain": {"chosen": id, "providers": [{"id", "name", "model",
  "address", "key": "set" | "not set", "shown": mask, "from": "typed here" | "the environment" | "", "ready":
  bool}]}, "voice": {"chosen": id, "engines": [{"id", "name", "key": "set" | "not set" | null, "shown"?, "from"?,
  "ready": bool}]}}` to the host and `{"host": false}` to anyone else. `POST
  /api/settings` takes any of `{"brain": {"chosen"?, "provider"?: {"id", "model"?, "address"?, "key"?}}, "voice":
  {"chosen"?, "key"?}}` and answers the new view. `POST /api/settings_test {"what": "brain" | "voice", "id"}`
  answers `{"ok": true, "seconds": N}` or `{"ok": false, "why": "..."}`.
- The page: `web/js/ui/settings/index.js makeSettings({root, post, get, latest, isHost, voice, toast}) -> {open(tab),
  close(), render(latest), isOpen()}`; tabs `sound`, `game`, `dm`, `voices`, `keys`. `web/js/core/keymap.js`:
  `actionOf(event) -> action | null`, `keyOf(action)`, `rebind(action, key)`, `defaults()`; the board's and the
  play screen's key handlers ask it.

## 5c. Heroes: the sheet, the inventory, levels, spells and rests

A hero is a full character by the SRD 5.2.1: a sheet (key C), an inventory with slots and a bag (key I), levels 1 to
4 at the act's milestones with the book's picks, spell slots and prepared spells, short and long rests. The design
and the shapes are in `docs/heroes.md`; where the build differs, the builders' notes say so at their top
(`docs/notes/heroes.md` for the server, `docs/notes/hero-windows.md` for the page). The one principle: whatever a
hero can do works as the book says; what the board cannot do yet is tagged "not in play yet".

A level that is due waits while the hero's choices of the level before are not made (one level at a time). Then the
hero's sheet says so ("Level 3 is waiting: make your level 2 choices first", the snapshot's `sheet.waiting`), and
the screen of the player who plays that hero shows it once as a calm note (docs/notes/last-fixes.md).

## 5d. A mature act

The owner, 2026-11-19: "an adult-centered campaign where, in addition to a story that might be serious, heavy ...
intense, we would also be able to have nudity, sexual encounters" and "please add nudity and sexual context to this
gothic campaign with the ability to romance other characters and potentially even multiples of them." The design is
section 7 of `docs/superpowers/specs/2026-11-19-gothic-campaign-design.md`; the build and its decisions are
`docs/notes/mature.md`. An act that does not ask for it is played exactly as before (its two DM prompts are the same
byte for byte).

- **The rating.** An act may say `"rating": "mature"`. Its story card carries an 18+ badge and the notice "A story
  for adults: desire, nudity and sex are part of it." (`game/content/mature.py`, `web/js/ui/stories.js`). The game
  asks for no agreement (the owner, 2026-11-22: "assume we're all adults"): Begin needs only what every act needs
  (`game/table/lobby.py`). Before that day every player ticked an agreement in the lobby; `Game.agreed` and the
  "agree" cue stay in the code so that an old save and an old log still read.
- **The level** (`Game.heat`), a table setting as the difficulty is: `veiled` (the default, and a new game's) or
  `explicit`. The host sets it in the lobby (under the difficulty, "Scenes") and in Settings > Game, at any time, also
  while paused (`POST /api/heat {level}`; anyone else 403). A change is one `state` beat and a calm note on every
  screen ("Scenes: Explicit"); the DM is told it from its next answer. Who is the host is the rule of section 5:
  this Mac, else the game's host; a screen that sends the id "host" is nobody (LESSONS R44).
- **What the DM is told.** A mature act's system prompt has one block after the act's house rules
  (`game/dm/prompt_mature.py`). First fixed rules, at both levels, that no act text removes: every character is an
  adult; nothing sexual is ever forced and there is no sexual violence; a
  vampire's or any creature's charm is a temptation the hero's player chooses, never a compulsion that plays the
  hero; a player's "no", "stop" or change of subject ends it at once and without comment (in code: a line that
  refuses the scene or the person ends an interlude, a passing negative such as "no teeth" does not:
  `game/dm/acts/refusal_words.py`); nothing sexual happens
  between two heroes unless both of their players asked for it in their own words; a scene of sex is played only
  inside an interlude. Then desire, courtship and nudity are told plainly, and the level, as an order: at `veiled` a
  scene that comes to sex is one line, then it cuts away to afterwards; at `explicit` the whole scene is played
  openly and at length, in plain explicit words, never faded or cut to afterwards, without a warning or a comment
  about the content, and inside an interlude VOICE's 2 to 4 lines and a house rule of short descriptions do not
  hold. The act's own `mature` lines follow, then how bonds move and THE ROMANCES (each courted person's draws, pace,
  refusals, jealousy and card). The block does not count against the prompt's length limit, so the cast is not cut
  further for it. Every turn where an interlude is open or could open (as for the reply length below) has an
  INTERLUDE part after the player's words: the hero and the people, the fixed rules again, then the level for that
  scene (at `explicit` 6 to 10 lines, about 300 words; at `veiled` one line and a cut). Why: at `explicit` GLM played
  as tamely as at `veiled` while the level only said "may", far up a long prompt (`docs/notes/loose-ends.md`).
- **Romance.** A person of a mature act may have a `romance` (`docs/contracts.md` section 1.2). The state keeps a bond
  for each hero and such a person (`Game.bonds`: stranger, warm, close, lover; saved). The DM's `bond` act moves it
  one step; the BOARD row of each courted person in sight ends "bond: Roman warm, Nina lover", and a JEALOUSY line
  states the fact when a person's `jealous_of` names someone close or lover with a hero this person is warm or more
  with, or when a person's `guards` names someone close or lover with any hero (a betrothed, a bride: jealous for
  someone else's sake, whatever they feel for that hero). A bond's beat carries the calm note every screen shows ("Dorka warms to Roman"); the hover label shows a
  person's bonds beside how they feel ("likes you; close to Roman"). A romance keeps its own rules in code, counted
  in events, never in time (`game/table/romance_pace.py`): a bond moves up at most once in 1 (quick), 2 (steady) or
  4 (slow) of the DM's replies in which that hero spoke with that person, and never past the romance's `limit`;
  moving down is always allowed.
- **The interlude.** The DM's `interlude` act (only for the hero whose player spoke, outside a fight, with people
  standing here who are lover with that hero (close was enough until the final play of The Invitation); refused when the player's words refuse the scene or the
  person) shows the card
  `art/cutscenes/<act>/<card>.jpg` full screen over the board (the party cards, the lines and the controls stay over
  it) while the reply's lines after the act play, with the romance theme (`music/themes/romance/`) as the snapshot's
  `music_scene`; one `state` beat opens it and one, after the reply's last step, closes it, and the board is back.
  Inside it the narration lint lets words of undress and of a bed pass (`game/dm/lint_undress.py`); every other rule
  holds, and outside it nothing changes: the figures stay clothed. In a mature act any say that names a child (the
  child words of `game/content/check_adults.py`) is refused (`game/dm/lint_adults.py`).
- **Reply length.** A turn of a mature act where an interlude is open or could open now (a courted person here is
  lover with the speaking hero) asks the brain for a reply of up to 8000 tokens (4000 otherwise:
  `game/dm/reply_room.py`, the reason in `docs/notes/mature.md`).
- **The check** (`game/content/check_mature.py`, `check_adults.py`): the rating, the `mature` lines and every
  `romance` as the contracts say, and in a mature act no person whose persona, looks, knows or romance texts call
  them a child or give an age under eighteen (a plain word check: what it cannot catch is in its file).

## 6. The contract between the DM and the game

**What the DM is told, every reply** (`game/dm/prompt.py`):
- System part (fixed for the game): who it is (the act's `role`, else the Dappled Downs' warm storybook narrator;
  docs/notes/act-voice.md), the tone, the act's house rules (a mature act: its block at the table's level, section
  5d), the contract below, the cast of the
  act (every person and creature, one line each: who they are and where they are), the kinds it may spawn, the
  items it may hand out.
- Turn part: **BOARD**: the zone, the party, and for every figure in the zone: id, name, kind, side, cell, the
  nearest named place, squares from each hero, what each hand holds, what is worn, what the model shows, how hurt,
  posted or following, and "cannot be harmed: <the act's sentence>" for a person the act spares. The things on the
  ground. The named objects and sets near the party. The exits and whether
  each is open. Then **FIGHT** (round, order, whose turn, action used, movement left), the WAYS of the creatures
  present, the open quests, the last lines word for word, and the player's message: who said it. An act that says
  `"brief": "near"` also gets **PEOPLE HERE** after the BOARD (`game/dm/prompt_people.py`, lesson 51): the four
  nearest people of the act within 8 squares and in sight, each with the whole persona, what they can hand out,
  what they KNOW and their SECRETS (kept until the person's own way, a won check or the proof in a hero's hands lets
  one out, then exactly as written), under the line "What is written here is the truth of this story. Never
  contradict it and never add to it: no new family, past, name or fact." Its own length limit; an act without
  `brief` gets exactly the prompts it had.
- The board block ends with: "Only these are here. Nobody and nothing else exists in this zone. To bring someone or
  something new, use spawn or give."

**What the DM may do**: one JSON reply with an ordered list of steps (`docs/contracts.md`):
- `say`: one line by `narrator` or by a figure on the board in this zone. Never by a hero (players speak for their
  heroes; a player's words are shown on every screen as their hero's line).
- Actions: `walk` (a person or creature to a figure, a named place or a cell; a hero only when their player asked),
  `spawn` (a new person or creature of a catalogue kind, placed beside someone, with a new name), `give`, `drop`,
  `pick_up`, `attack` (rolled by code; never at a person the act spares), `check` (a hero's ability check or save: code rolls it and asks the DM again
  with the result), `fight` (start one with named figures), `catch` (beat, befriend or trick: the page bursts out;
  in an act whose `defeat` is `slay`, lay it to rest or trick it), `flee`, `join_party` / `leave_party` (a
  companion, a hired guide), `travel` (through a named exit, the whole party), `quest` (open a hidden quest, or
  finish one whose rule is "the DM says so"; only in an act whose quests finish), `unlock` (a story-locked door,
  when its keeper stands near or a hero has its key; only in an act with such a door, whose shut ones the turn part
  lists as LOCKED DOORS), `bond` and `interlude` (only in a mature act: section 5d), `emote`, `end_turn`. Each action
  names ids from the board, never free text.
- Top-level `uses_action` (in a fight: did the hero's talk or trick do something).

**How a reply is checked** (`game/dm/acts/`, `game/dm/lint.py`): the steps are applied in order to a copy of the
state. An action whose ids are not on the board, that breaks a rule (a posted figure walking away, a creature
attacking out of its turn, a hero moved without their player's word, an item the giver does not hold) is refused.
Each `say` is linted: the speaker must stand on the board here; a capitalised name that is nobody in the act is
refused; a known figure said to arrive, stand, run or act here must be here; a thing said to be held, worn or lying
around (a word from the items, kinds, sets and a list of common props) must be on the board; in an act whose
`defeat` is `slay`, a figure standing here is never told dead, slain or laid to rest before the attack or catch step
that ends it (`game/dm/lint_dead.py`); inside a mature act's interlude, words of undress and of a bed are not held
to the board (`game/dm/lint_undress.py`); a figure whose `voice_of` (its own, else its kind's) is "none" has no
`say` at all, and one of "few" says four words at most (`game/dm/lint_voice.py`). Refusals go back to the
brain once, with the reasons, for a repaired reply. What still fails after the repair is dropped, and the drop is
logged. Only a checked reply is committed, voiced and shown.

**What happens is shown** (code rules, not prompts): a hit flashes and staggers the figure; a creature that is hit
drops what its right hand (else left hand) holds onto its square; a caught creature drops everything, bursts into
paper pages that fly to Folio, and leaves the board (in an act whose `defeat` is `slay`, a creature at 0 HP drops
everything, falls, lies a moment and fades out: `slain`; one laid to rest or tricked fades in a pale rising light:
`rested`; every word the DM is given about it comes from `game/rules/defeat.py`); a quest whose `done` rule holds
is marked done by the game, outside a fight, when a job settles (a walk that makes a rule hold, a door its key
opened, starts that job at once: `game/table/commands.py` move_due); a fleeing creature walks along a real path to its flee point
and leaves through it (Nib dives into the old well and stands in the Underburrow afterwards); a spawned figure
walks in from the nearest edge or door; a hired guide follows the party through exits.

## 7. Travel and cutscenes

- When one hero goes through an exit, **every hero on that zone goes, and every figure with `follows: party`**.
  They arrive on free squares beside the way back, never on an exit or under a set. Not in a fight.
- **A beaten party.** When a fight ends with every hero down, the heroes come round where they lie at half their
  health and the foes that beat them go on the rematch record. An act with a `refuge` (`{"zone", "place",
  "line"}`) carries the party there instead: each hero stands again at 1 HP, the party is put on free squares at
  that place (a travel when it is another zone), `Game.defeats` counts it, no rematch is recorded, and the DM tells
  the defeat, where they wake, the act's line and how many times it has happened (`game/table/refuge.py`).
- A cutscene's `when`: the story starts, a zone entered, a person met, pages home, a quest done, the party in a
  zone (`"in"`, with another trigger: "The crypt opens" plays only in the churchyard) (`game/table/triggers.py`);
  several at once must all hold. A meeting is also looked at after a round of ambient life (a person who walked back
  within reach of a hero is met then, not at the hero's next walk).
- **The story moves a person** (`"moves": [{"when": {"quest"}, "zone", "cell"}]` on a person of the act,
  `game/rules/story_moves.py`): when a quest finishes the figure goes there once, walking out through the nearest
  way out when a hero sees it (a `flee` cue), else at once, with a quiet `story_move` beat; the BOARD says where they
  went.
- A cutscene is cinematic (the owner, 2026-11-22): its painting fills the screen for the whole scene, with the
  speaker's painted face at a side and only the words and Skip over it (`web/js/ui/cutscene.js`); the figures take
  their places on the board under it. A mature act's interlude is not a cutscene: its card stays while its own
  reply's lines play, then the board is back (section 5d). A cutscene's fixed lines are voiced, then the DM plays its
  beat. An arrival cutscene starts after the whole party has arrived. A cutscene speaker must stand on the board in
  that zone (the check fails otherwise). The Underburrow's toll kobolds meet visitors at the ladder, speak, then walk
  back to their bridge.
- **The curtain: the order of what a screen shows** (`web/js/play/curtain.js`, `web/js/play/staging.js`; the owner,
  2026-12-01: "It should have been done in order, saving the resources for when they're needed. It should have felt
  smooth. And it should be throughout the whole campaign, the whole game. Always."). The board is the last thing to
  load, and nothing shows it, or the controls over it, before it stands. While the curtain is down the board gets
  no state: nothing of it loads, draws or moves, and the controls are put away (`body.curtain`).
  - It is down from a game's first beat until the first thing that game shows. A new game opens on its intro's
    painting. A loaded game, a page loaded again and Continue on the title open on the board with its controls,
    never on the controls over an empty screen.
  - It is down while a cutscene's painting is up. One scene after another (the intro, then the act's opening scene)
    keeps the painting up: the board does not show in between.
  - A beat whose next beat to show is a scene lowers the curtain as it ends: a travel into a zone with an arrival
    scene does not load that zone only to cover it.
  - Under the painting a cue is not played on the board; its state stands there when the curtain rises.
  - At a scene's `off` beat the painting stays until the board has taken the state it waited with and stands (its
    zone loads only then, if it has none). Then the painting goes and the controls come back.
  - The board's watchdog does not take a board under the curtain for a stuck one (`web/js/ui/board-watch.js`).

## 8. The 3D board

- **Units**: 1 world unit = 1 square = 5 ft. Ground: the zone's painted ground image on one plane, grid lines,
  marks (path, hover, exit rings). Scenery: houses built from the map and the kit recipes (a house opens its roof
  and lowers its near walls while a hero is inside), 3D sets from CC0 packs, rock and chasm, painted plant cards
  (scenery only). Lighting per zone: a preset by name, or the zone's own values over a preset (a sky, a low sun, a
  haze; `web/js/board/diorama/lighting.js`). Every piece of a building and a room can be tinted from data (walls,
  roofs, gables, doors, windows, furniture, a placed set: `docs/contracts.md` section 1.3).
- **The edge of the map** (the owner, 2026-11-23, `docs/feedback/2026-11-23-the-edge-of-the-map.md`): no line where
  the map ends. The land runs on past it, the zone's own wood and roads, and melts into the haze; the wood on the
  camera's side steps out of the way. A road off the map has a door of soft light a few squares up the road, its light
  lying on the road toward the hero: faint at rest, welling up under the pointer.
- **Figures**: one body each, the GLB model (meshopt). Rigged models play `idle`, `walk`, `attack`, `hit`, `fall`
  with clips held in place; static models move like figurines (hop, breathe, lunge, shake, tip). Held items ride
  on the hand bone; worn items on the head or back bone; static models carry props at fixed offsets.
- **Covered figures**: where scenery stands between the camera and a figure, the figure's own model is drawn again as
  a flat silhouette in its side colour over the scenery (a second draw of its meshes with `GreaterDepth`). The
  scenery never changes and the figure is never swapped.
- **Who is speaking**: while a line plays, the speaker's figure gets a bright speaking ring and a raised name plate;
  its silhouette pulses if covered; the subtitle bar names the speaker; the camera eases to them if they are off
  screen. The narrator has the subtitle only.
- **Cues** come with beats: walk (along the server's route), attack (the item's move), hit, miss, drop, pick up,
  give, flee (walk then leave through the exit), burst (pages), slain, rested (a pale light), fade (let go, gone by a
  bargain: no light), spawn, travel, emote.
- **Camera**: per screen. Drag pans, right-drag turns and tilts, the wheel zooms, W A S D held move the view the way
  the camera faces, Q and E turn 45 degrees a tap and keep turning while held (never while typing).
- **Hover**: everything a player can use or talk to (doors, ways out, named objects, people and creatures, things on
  the ground) lights up from within under the pointer and its name shows by the pointer with a plain hint of what a
  click does. A figure inside a building no hero is in is out of sight: not drawn, no plate, no silhouette.

## 8a. Sight, fog of war and hostility

**Sight.** A square is *seen* when a standing hero, or anyone travelling with the party, has it within the zone's
sight radius (`light`, in squares) and in a clear line: walls, shut doors, windows and tall sets block the line (a tall
set seen at one square is seen whole); an
open door lets it through. A square is *known* once it was seen (kept per zone in the save). The server works this
out after every move and puts it in the snapshot: `map.fog = {"seen": "<hex>", "known": "<hex>"}`, one bit a square,
row by row.

**What follows from sight, everywhere:**
- The snapshot carries only the figures and ground items that stand on seen squares (heroes and followers always).
  A figure that leaves sight leaves the snapshot; the board fades it out. A figure inside a shut building is
  simply not seen.
- The DM's BOARD lists only what is seen, and names known places. A line spoken by someone who is not seen is
  refused ("X is out of sight"). Someone who must speak walks into sight first.
- A hero walks only to known squares ("You have not seen that place yet.").
- The board: never-seen ground and scenery are dark; known but unseen is dimmed and shows no people; seen is lit;
  the edge is soft and moves smoothly as the heroes walk. Ways out show only once known.

**Hostility.** The ring under a figure tells its side: red hostile, green friendly (the party, the companion,
allies), yellow neutral. A person the act spares keeps their side's ring (the lord of The Invitation is neutral:
yellow); nobody can harm them (section 3). A player's own hero has a second, bright inner ring. Hovering a hostile shows a sword;
holding Shift over a figure tints what it watches (`GET /api/watch`: the squares it notices a hero on, walking
normally and sneaking, and where it can walk in one turn; docs/sight-and-sneak.md sections 4 and 5).

**Enemies see you** (docs/sight-and-sneak.md, the owner's words of 2026-11-17). Every hostile sees a **cone** in front
of it: its `facing` (the way it last stepped or struck; a placed figure's entry may give it), `cone` degrees wide
(180 when its entry and its kind give none) out to its `sight` (4 squares when not given), and it **hears** a hero
walking normally within 2 squares all round; a kind with blindsight notices all round within it (never past its
sight). Always a clear line. A hero who **sneaks** (`POST /api/sneak`, outside a fight; a fight's start ends it) is
noticed only in the near half of the cone (`ceil(sight / 2)`) and is never heard. One rule decides every "does
this foe see that hero" (`game/rules/notice_rule.py`): the notice after a walk, where a walk stops, Hide, and the
opening blow. A walking hero stops on the first square where a hostile notices it, and the fight starts at once.
The hostiles that saw the hero act first in the first round, in their own initiative order, then the heroes; a hero
whose attack started the fight acts first instead. By the book (SRD 5.2.1), a hero's attack with an attack roll on a foe whose
watch has not noticed the party, from a square where that foe does not notice the hero as it stands, has advantage
("Unseen: advantage"), and the foes of that watch are surprised: they roll initiative with disadvantage
(`game/rules/opening.py`). Against foes that beat the party in their last fight (a rematch,
`game/rules/fight.py` `rematch`) every hero acts before every foe, whoever saw whom. When the foes notice the party
or a hero's blow opens it, the DM is told the heroes are ready for them this time; a rematch the DM starts with its
own `fight` act tells it nothing (it chose that fight). Hostiles that talk first (`talks: true`) speak before they
fight. The notice is never told before the dice: when a hostile acts first, its turns are played and the DM tells the
notice and the blows the dice made in one go; when a hero acts first, the DM tells the start and no blow.

## 8b. Decisions: a System One for the world

A decision model (Cloudflare Clef over Workers AI, the free daily allowance only) makes the many small choices
around the story: townsfolk going about their jobs (silent), whom a creature goes for, whether a player only
asked to walk, how people feel about the party, how convincing an argument was. Code lists the options, the model
gives each a probability, code rolls on them and stages the pick through the usual checked calls; with no keys or
over the daily cap every choice falls back to code. Critters (rats, frogs, butterflies, crows) are board
decoration moved by each screen. The design: `docs/decisions.md`.

## 9. Voices and speech to text

- Every speaking character has a voice in `catalog/voices.json`, checked at load. The narrator has one too.
- `voice/speaker.py`: one Kokoro worker voices lines in order into `saves/<game>/audio/<seq>.wav`. A beat carries
  the audio URL at once; the URL answers when the file is ready (up to 20 s). A line with no voice plays as text.
- Speech to text: the browser records while a key or the mic button is held, the server transcribes (Parakeet on
  an Apple silicon Mac; Groq Whisper when `GROQ_API_KEY` is set, for a machine without Parakeet), the words land in
  the draft box, the player sends.
- Development and playtests use only free engines: GLM (flat subscription), Kokoro, Parakeet. ElevenLabs (voices)
  and Gemini (a brain) are in the host's settings (section 5b): each needs its key and the host's choice, and in
  development the owner's yes.
- Music, as the old game had it, and more (docs/notes/music.md). The title theme plays on the menu screens
  (`web/js/play/music.js`). In play a zone plays its own: the library is `music/<place>/<mood>/<file>.mp3` (the old
  game's layout; the server lists it at `/music/library.json`); a zone names a mood folder for each state of play,
  `"music": {"place": "village", "explore": "grim", "danger": "dread", "fight": "combat", "boss": ...}`, and a named
  place indoors may name its own (the inn), heard while a hero stands inside the roofed building that holds its
  square. The server puts the state in the snapshot, one word (`music`, `game/rules/music_mood.py`): explore;
  danger when, outside a fight, a foe stands in the party's sight (section 8a); fight; boss in a fight with a person
  the act marks `"boss": true`. The page follows a higher word at once and a lower one only after three game events
  (`web/js/play/music-mood.js`: no flicker, no clock); the end of a fight is itself the event that brings the music
  down, even when nothing happens after it. One pure function chooses (`music-choice.js` `trackFor`): boss
  falls back to fight, fight to danger, danger to explore, a place's music to its zone's, a folder not made yet to the
  next. A cutscene may name its track (`music_scene`), played through its card and lines; one that names none hushes
  the music while its card shows. The player (`music-player.js`) only plays: a crossfade from folder to folder, a
  duck under every voice line, Sound off and `?mute=1` silence it.
- Ambience, a second quiet layer under the music (`web/js/play/ambience*.js`): the zone's loop
  (`"ambience": "winter-wind"`, `music/ambience/winter-wind/`) plays outdoors; while a hero is inside a building the
  page's audio graph hushes and muffles it (a gain and a low-pass filter) and the place's own loop (the inn's
  `hearth`) plays. Its level is its own (Settings > Sound > Ambience volume). Every level (the music's 0.18, the old
  game's duck of 0.12, the ambience's) is in one file, `web/js/play/music-levels.js`. Nobody on the project can
  hear: each level and track was chosen from its recorded place, mood and prompt, and the owner's ear decides.
- The soundtrack is made in advance from a world's music sheet (`content/worlds/<world>/music.json`) with
  `python -m tools.music` (section 12): the old game's tracks are adopted where they fit (free), the rest made with
  Lyria through the Gemini key under the money rules. A folder the sheet plans and nobody made yet is no content
  check problem; the page falls back until it is made.

## 10. Module layout

Python package `game/` (each file one concern, under 300 lines):

| Folder | What it holds |
|---|---|
| `game/config.py` | settings from the environment |
| `game/content/` | `load.py` (content into frozen dataclasses), `check.py`, `heroes.py` (ready heroes into sheets) |
| `game/state/` | `model.py` (dataclasses), `store.py` (save, load), `view.py` (the public snapshot) |
| `game/rules/` | `dice.py`, `grid.py` (cells, distance, sight lines), `path.py`, `sheet.py`, `attack.py`, `checks.py`, `fight.py` (order, turns, budget), `tactics.py`, `travel.py`, `notice.py`, `items.py` |
| `game/dm/` | `brain.py` (GLM, backup off), `prompt.py`, `board_text.py`, `reply.py`, `acts.py`, `lint.py`, `turn.py` |
| `game/table/` | `identity.py`, `seats.py`, `floor.py`, `passing.py`, `beats.py`, `commands.py`, `commit.py`, `table.py` |
| `game/voice/` | `kokoro.py`, `speaker.py`, `tags.py`, `stt.py` |
| `game/server/` | `http.py` (routes), `sse.py`, `files.py` |

Browser `web/js/` (each module one feature, explicit imports):

| Folder | What it holds |
|---|---|
| `net/` | `api.js`, `stream.js` (SSE: hello, beats), `me.js` |
| `play/` | `timeline.js` (pure beat queue), `player.js` (plays beats), `audio.js` |
| `board/` | `stage.js`, `camera.js`, `ground.js`, `marks.js`, `models.js`, `figure.js`, `clips.js`, `props.js`, `xray.js`, `speaking.js`, `cues.js`, `pick.js`, `diorama/*` (ported houses, sets, terrain, light) |
| `ui/` | `lobby.js`, `subtitles.js`, `composer.js`, `mic.js`, `turnbar.js`, `dice.js`, `party.js`, `log.js`, `cutscene.js` |

Tests: `tests/` (pytest, behaviour first, a fake brain that replays scripted replies) and `tests/js/` (node:test for
the pure browser modules). Tools: `tools/playthrough/` (two seats over HTTP and SSE, the real GLM brain, headless
muted Chrome screens with their own profile for screenshots).

## 11. What is ported from where

| New | From the old project | How |
|---|---|---|
| `game/rules/dice.py`, `attack.py`, `checks.py` | `dm/rules/rules.py` | the pure functions, strict stat names, advantage as two booleans |
| `game/rules/path.py`, `grid.py` | `dm/rules/pathing.py`, `maps.py`, `fog.py` sight | port |
| `game/content/heroes.py` | `dm/rules/hero.py`, `choices.py`, `items.py` | port; the 11 ready heroes frozen as checked JSON |
| `game/dm/brain.py` | `dm/story/brain.py` | port, then one JSON reply, deadlines, real token counts |
| `game/voice/kokoro.py`, `tags.py`, `stt.py` | `dm/voices/` | port with injected paths; casting replaced by `catalog/voices.json` |
| `game/table/identity.py` | `dm/server/lobby.py identify/outsider` | port exactly (hub contract) |
| `web/js/board/camera.js` etc. | `web/js/board3d/geometry.js`, `rig.js`, `stand.js`, `clips.js`, `models.js`, `motion.js`, `ground.js`, `marks.js`, `diorama/*`, `gear/attach.js`, `vfx/parts.js` | port file by file; drop sprite bodies, see-through tricks, fallbacks |
| `content/` | `worlds/runaway-bestiary.json`, `web/battlemaps/{thimblewick,underburrow}.json`, `web/kit/`, `web/models.json`, `web/rules/`, `web/items.json` | split into world, act, zones, catalogues; content fixed |

Not ported: the flat and paper boards, sprite bodies, portraits on the board, medals, faces, the runtime casting and
cast book, the codex that files invented things, the other worlds, the map generator, the world builder, macOS
`say`, Chatterbox, Gemini TTS, the renown book, the story pulse, emotes menu, voice chat between players (later).

## 12. Extending the game

The engine is built so that adding to it is one small, checked step, never a hunt through the code.

**Everything a campaign is, is data.** A new item, skin, creature kind, person, quest, cutscene, zone or act is a
JSON entry in `content/`. No code changes for content. `content/README.md` gives each format with an example.

**One gate: the content check.** `uv run python -m game.content check` (also run at every server start and in the
tests) loads everything and lists every loose end, so a mistake is found before play, not in play. It grows with
every lesson. Today it checks: every model, set, prop and voice exists; every id that one file names exists in
another; every exit links both ways or says why it is closed; every placed person and named thing can be walked to;
every creature has its three ways out and somewhere to flee if its rules say it flees; every cutscene can fire and
its speakers stand on the board; every quest has a giver who exists and an end the act can reach; every item a text
hands out is in the catalogue; no text names a visible thing that no figure holds, wears or shows. A lesson from a
playtest becomes a new check, with the date and the reason, in the same change (`docs/LESSONS.md`).

**One registry for each kind of behaviour.** Each entry is one small file with its own test:

| To add | Write | It then appears in |
|---|---|---|
| something the DM can do | `game/dm/acts/<name>.py`: its fields, its rules, how it changes the state | the DM's prompt, the reply check and the board, by itself |
| something the board shows happening | a cue in `web/js/board/figures/cues.js` (`cue-things.js`, `cue-leave.js`) | every screen, when a beat names it |
| a way an item is used (a new weapon move) | an entry in `web/js/board/figures/attack-moves.js` (the weapon in the hand: `weapon-moves.js`) and the `use` list | every item with that `use`, whatever its skin |
| a moment a cutscene can start | `game/table/triggers.py` | any act's cutscene `when` |
| a rule an act chooses (how a creature ends, quests that finish, a beaten party's refuge) | an act setting with today's rule as its default, its check in `game/content/check_<rule>.py` and its words in one table (`game/rules/defeat.py`); docs/notes/act-rules.md | any act that names it; the others play as before |
| a way a quest finishes | a rule in `game/rules/quests.py` (`gone`, `enter`, `holds`, `quests`, `unlocked`, `told`) and its check in `game/content/check_quests.py` | any quest's `done` |
| a creature's own words for its end, a person the story moves, a friend who fights, a thing thrown that harms only some kinds | `"gone"` and `"moves"` on a person (`game/rules/defeat.py` `own_words`, `game/rules/story_moves.py`), a follower with attacks (`game/rules/allies.py`), an item's `stats.thrown_at` and a kind's `tags` (`game/rules/flasks.py`); docs/notes/crypt-fixes.md | any act, person, item or kind that names it; the others play as before |
| a person nobody can harm, a door the story opens, a kind of one world only | `"spared"` on a person (`game/rules/spared.py`), a story lock on a door (`game/rules/doors.py`, the `unlock` act), `"worlds"` on a kind (`game/content/load.py`); docs/notes/spared-locks-kinds.md | any act, zone or kind that names it; the others play as before |
| what the DM keeps, who has no words, a stock handed out once, a romance's pace and limit | `"brief": "near"` on an act (`game/dm/prompt_people.py`), `"voice_of"` on a kind or person (`game/dm/lint_voice.py`), `{"item", "count"}` in a `stock` (`game/rules/stock.py`), a romance's pace in talks and `"limit"` (`game/table/romance_pace.py`); docs/notes/last-fixes.md | any act, kind or person that names it; the others play as before |
| how a creature fights | a named tactic in `game/rules/tactics.py` | any kind or person with `"tactic": "<name>"` |
| a class ability or spell | an entry in the hero's `attacks` (roll, uses, range, use) | the turn bar and the rules |

**Tools for building fast (the campaign engine).** Each is one command; the paid ones keep the money rules in code
(`--yes "<the owner's words>"`, `--cap`, a line in `docs/spend.md` before each call and its real after, one try a
step, `--again` with new words for a second) and their tests use a fake HTTP layer.

| Command | What it does |
|---|---|
| `uv run python -m game.content check` | every loose end of every campaign (the gate above) |
| `uv run python -m game.content new item <id>` | an item of the shared catalogue |
| `uv run python -m game.content new person\|zone <id> [--world W] [--act A]` | a person or a zone in an act (default: the first world's first act) |
| `uv run python -m game.content new world <id> [--act A] [--zone Z]` | a world, its first act and its start zone; the world's folder may hold its sheets already (no `world.json` yet) |
| `uv run python -m game.content new act <id> [--world W]` | an act of a world, starting in its first act's start zone |
| `uv run python -m tools.figures plan\|sheet\|paint\|model\|shrink\|adopt\|prop\|face <world> ...` | a world's figures from its casting sheet (`content/worlds/<world>/casting.json`): a Gemini painting, Tripo's model, rig and clips, the shrunk file, the catalogue entry; props (`"props"`) from words with Tripo text-to-model into `art/kit/models/made/`; the turn strip's face cut from the painting into `art/faces/<world>/` (free, a figure's own `"face"` box when the default does not fit) (`tools/figures/README.md`) |
| `uv run python -m tools.pictures plan\|sheet\|paint <world> [<card id>...]` | a world's pictures from its picture sheet (`pictures.json`): the cover, cutscene and interlude cards into `art/cutscenes/<act>/`, a zone's ground into `art/kit/grounds/` with its kit index entry (`tools/pictures/README.md`) |
| `uv run python -m tools.music plan\|adopt\|make\|sheet <world> ...` | a world's soundtrack from its music sheet (`content/worlds/<world>/music.json`): what every zone, indoor place, state of play and cutscene asks for and what is left to make (`plan`, free), the old game's tracks copied with their credits line (`adopt`, free), one Lyria track a track through the Gemini key (`make`, paid), a page to listen in `recordings/music/<world>/` (`sheet`) (`tools/music/README.md`) |
| `uv run python -m tools.odds [--campaign <act> --foes <id,...>] [--all-levels]` | the odds of a fight with the real rules and seeded dice: the first campaign's pie fight, or any campaign's placed foes against every pair of its ready heroes; `--level <n>` levels the heroes, `--heroes 1` counts each hero alone, `--friends <id,...>` puts the act's people beside them, `--moved` stands the foes where their story moves send them (`tools/odds_party.py`) |
| `web/dev/board.html?zone=<id>&world=<world>` | a zone of any world without a game (`web/dev/board-query.js`) |
| `web/dev/figures.html?cast=<world>/<id>,...` | figures side by side, with their items in hand, playing every cue |
| `tools/playthrough/` | a script on two seats against the real DM, with screenshots |

The project skills (`.claude/skills/`) give the steps for each job: adding a figure, an item, a zone, an act, a DM
action; checking the board on screen; playing two seats. `docs/notes/engine-tools.md` has the order of the tools
for a new campaign.

**Acts and worlds.** A world lists its acts in order. An act names the zones it opens and when. A hero's sheet is
its own file and travels from act to act: levels, abilities, inventory and equipped items with their skins. Zones
belong to the world, so a later act can reopen an old zone with new people in it.

**The DM adding new things in play (designed for, built after the slice).** The DM never invents by narrating. It
asks the game for something new with an action (`propose`: a creature, an item, a place or a scene, with a short
brief). The game builds it as content in the game's own overlay (`saves/<game>/content/`, loaded on top of the
world's content) from what exists: a catalogue kind with a new name and persona, a base item with a skin, a zone
from a zone template dressed with kit sets, a scene as a cutscene entry. The same content check runs on the new
piece. Only when it passes can it enter the board, through the usual actions (`spawn`, `give`, an exit that opens).
A new 3D model is a paid, slow job: it runs in the background within a budget the owner sets, the story goes on with
what exists, and the new thing appears only when its model is ready. Nothing ever shows as a stand-in.

## 13. The first slice and done

The opening in Thimblewick (inside the Inkwell Tower), the pie thieves Nib and Gorp in Well Lane, the old well, and
the arrival in the Underburrow with its cutscene, for two players on two screens. Done means: two seats play it from
the first line to the Underburrow with none of yesterday's failures (`docs/acceptance.md`), the checks are green
(`make check`), and the result was watched on screen at close range. The first fight is meant to be easy (any two
heroes who simply attack win at least 9 in 10, and so does a beaten party in the rematch below the well): count its
odds with `.venv/bin/python -m tools.odds` (the real rules, seeded dice only; the counts are in
`docs/notes/rules-and-state.md`).
