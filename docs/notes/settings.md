# Settings panel, key map and sound settings (page side)

docs/SPEC.md 5b "Settings" and its seams. Built 2026-11-15 by the settings-page builder.

## Files

- `web/js/ui/settings/index.js` `makeSettings({root, post, get, latest, isHost, voice, toast, target?})` ->
  `{open(tab), close(), render(state), isOpen()}`. Builds the panel inside `#settings`: a header with Close, the
  tabs, one pane per tab. `target` (default the window) hears keydown in the capture phase: a key being chosen in
  Keys and Esc go no further (`stopImmediatePropagation`). `ui/menu-keys.js` also leaves keys alone while
  `settings.isOpen()`.
- `sound.js` (Sound), `game.js` (Game: `ui/difficulty.js` with the new `host()` option), `dm.js` and `voices.js`
  (specs for `service.js`), `service.js` + `service-parts.js` (the DM and Voices tab: list, editor, Use, Test,
  Save), `keys.js` (Keys), `parts.js` (rows, choice buttons, text and key fields).
- `web/js/core/keymap.js`: `ACTIONS`, `defaults()`, `current()`, `keyOf(action)`, `actionOf(event)` (null with
  Ctrl, Cmd or Alt), `actionOfKey(event)` (any modifier: for keyup), `rebind(action, key)` (swap), `reset()`,
  `onKeysChange(fn) -> off`, `keyName(key)`. localStorage `"keys"` holds the whole map; a value that does not parse,
  is not an object, names a fixed key (Esc, Enter, Tab, a modifier) or puts two actions on one key is not used.
  A key whose letter no action has is also looked up by `event.code` ("KeyA" is "a"), so another keyboard layout
  works.
- `web/js/play/audio.js` `makeVoice` gained `volume()`, `setVolume(0..1)`, `speed()`, `setSpeed(n)` and
  `onMuted(fn) -> off`; it reads localStorage `"voice-volume"` and `"voice-speed"` when made (a reload), and
  `"muted"` stays the mute button's flag (read by `play/timing.js soundFlags`, with `?mute=1`).
- The board (`board/keys.js` held moves and turns, `board/controls.js` the tap turn of Q and E) and the play screen
  (`play/keys.js`, `play/controls.js`) ask the key map. A rebind lets go of every held camera key.
- `web/css/settings.css`.

## Decisions

- **Choosing is separate from looking.** In DM and Voices a click on a provider or engine opens it below the list;
  "Use as the DM" / "Use this voice" makes it the one in use at once (with whatever was typed into its fields).
  Clicking a provider to set its key never chooses it. A provider that is not ready shows "not set up", its Use
  button is disabled and reads "Not set up", and the tab refuses it even if clicked.
- **Save** sends only what changed for the open provider (`model` when typed over and not empty, `address` for
  Custom when changed, `key` when something was typed). "Nothing to save." when nothing did. The key field is a
  password field, never filled from the view, emptied after every send (taken or refused).
- **Test** first saves what was typed (so the test uses it), then `POST /api/settings_test {what, id}` of the open
  one; "Works (1.2 s)" with one decimal, else `why`, else the server's error.
- **Custom's address** field shows for the provider whose id is `custom`; every provider has a model field; the key
  field shows when the view's `key` is not null (Voices: ElevenLabs only).
- **Speech speed** above 1x plays on the `<audio>` element with `preservesPitch` (the Web Audio clock would make
  voices squeak); at 1x the clock plays the clips as before. A line without voice lasts `ms / (?speed x speech
  speed)`.
- **End my turn** (no key at first) clicks the turn bar's real End turn button (`#turnbar.mine .end`, not hidden),
  so the bar's once-a-turn rule (LESSONS 40) holds for the key too.
- **The panel's place**: at the left, clear of the roll card's column; centred over the lobby and the menu screens
  (`body[data-phase="lobby"|"menu"]`). z-index 18: over `#menus` (12) and the lobby, under the toasts.

## Open

- The HUD's mute button repaints only on its own click; when Sound > Off is pressed it shows the old state until the
  next paint. `voice.onMuted(fn)` is there for `ui/hud.js` (menus builder's file) to repaint.
- Not yet seen on a screen or played with two seats by this builder (no browser allowed in this round).

## Fixes after the two-screen critic (settings-page)

- Skip (N) takes a key in a field only in the empty text box itself (`#draft`, play/controls.js `inDraft`). In the
  name question, or the API key, model or address field, every n is typed and the spoken line goes on.
- A line muted in the middle at a speed above 1x (the `<audio>` path) keeps its later clips muted: `voiced()` sets
  `audio.muted = tuning.muted` for each clip, no longer `false`.
- The open settings panel stops every key other than Esc and a key being chosen at the window's capture phase
  (`stopPropagation`, not `preventDefault`): the talk key, skip, End my turn, W A S D and Q E no longer act on the
  game behind it. The panel's fields still type; the confirm's own capture listener still hears Enter and Esc.
- Close and Esc empty every `.key-input` (a typed key that was not saved does not stay in the page).
- settings.css centres the panel on `body[data-view]` title, stories, name, waiting and lobby (there is no phase
  "title"). What a player sees: Settings opened from the host's title over a game in play now stands in the middle
  of the screen over the title menu, as over every other menu screen, no longer as the left sheet. Over the board
  (view play) it is still the left sheet.

## The music volume (2026-11-15)

- Settings > Sound has "Music volume" (`.music-input`, 0 to 100 %, step 1) right after "Voices volume", when
  `makeSettings` is given `music` (main.js gives `play/music.js` makeMusic). It sets the title music's volume at once
  and keeps it in localStorage `"music-volume"` (0.18 at first, as the old game). Sound off pauses the music too;
  `?mute=1` never plays it. The tab's lead reads "How the voices and the music sound on this screen."
- `settings.css` was 351 lines: the DM and Voices lists and the Keys tab moved to `web/css/settings-lists.css`.
- Tests: `tests/js/settings-music.test.mjs`; `settings-fakes.mjs` `panel({music})`.

## Seen on screen (menu playtest, 2026-11-15)

Run `recordings/menu/t1/` (shots `s/02-settings-*.png`, `08-*`, `18-*`, `19-*`, `23-*`, `25-*`, `27-*`).
- Every tab opens from the title; over the menu screens the panel now stands in the middle from top to bottom (it
  stood at the top edge: `justify-content: center`, `menu-looks.test.mjs`) and scrolls inside itself; at 1024x768
  the Keys tab fits (646 px of 768).
- The speech speed (1.25x) and a key (Move the map up on K) held over a reload; "Back to the defaults" put W back
  and said "Every key is back where it was." In the fight K moved the map and W did not; "End my turn" on X ended
  Nina's turn.
- Game tab in play: Hard, then Fire bolt read "vs AC 14" on Nib (12 + 2); Story again.
- DM tab as the host: GLM in use; Claude and Custom "not set up"; OpenAI "not set up" until the made-up key
  "test-key" was saved: the field emptied, it read "set", and neither the page, nor the `/api/settings` answer,
  nor `server.log` held the text; `root/data/settings.json` is `-rw-------`. As the guest: only Sound and Keys; a
  POST to `/api/settings` and `/api/settings_test` answered 403 "Only the host can do that."
- The one paid check: Gemini's Test pressed once: "Works (1.5 s)" (43 tokens in, 5 out); GLM stays in use
  (Gemini was opened and tested, never made the DM). `docs/spend.md`.
- With a roll held and Settings open at 1024x768 the panel (16..620 px) stays clear of the roll card (636..996 px).
- "Saved." shows twice after Save (the toast at the top and the line in the editor); left as it is.

## Seen on screen (menu critic, fixes, 2026-11-15)

Run `recordings/menu/f1/` (shots `s/01-*`, `s/02-*`).
- The panel over the menu screens was centred on each tab's own height, so its top and tab row jumped by up to
  220 px from tab to tab. Its top now stands where the tallest tab (DM with its editor) would stand centred,
  `max(var(--gutter), calc(50vh - 350px))`, and each tab grows down from it (`settings.css`;
  `settings-looks.test.mjs`, `menu-looks.test.mjs`). Measured at 1600x857: the tab row at 155 px on Sound, Game,
  DM, Voices and Keys; at 1440x900 it stands at about 171 px on each (`01-settings-tab0/2/4.png`). Decision: no
  fixed height, so the short tabs (Sound, Game) are a short panel, not a tall empty one.
- The key caps, model names, "in use", "not set up", "set", the values and the lines under the lists were in the
  system sans-serif. The key caps are now in Cinzel (small caps, like the tabs), the rest in the game's serif, the
  tags in italics; `settings.css` and `settings-lists.css` use no `--sans` (`settings-looks.test.mjs`). Seen:
  `01-settings-tab2.png` (DM), `02-keys-reset-1024.png` (Keys after "Back to the defaults", at 1024x768).

## A set key shows masked (2026-11-16)

The owner: "I want to be able to know that I have a key set for a certain provider, for example, by showing that a
masked key with just the few of the beginning and last values in the UI." The host's view carries `shown` (the first
four and last four characters; dots for a key shorter than twelve; `game/settings.py` `mask`) and `from` ("typed
here" or "the environment") for every provider and for ElevenLabs. The page shows the mask in the list
(`.choice-key`) and with its source beside the key field (`parts.js` `keyWords`); the field is never filled, a
guest gets nothing. Tests: `tests/test_settings_masked_key.py`, `tests/js/settings-key-shown.test.mjs`. Seen on a
remote screen with made-up keys: `recordings/mine/key-a/dm-masked-typed.png`.

## The Usage tab (2026-11-18)

The owner: "a way for me to see how much we have left ... on 11 Labs ... out of the quota for the decision model
... and ... on Gemini ... no keys should be visible". SPEC 5b "Usage", contracts `GET /api/usage`.

Built:
- Server: `game/usage/` (`view.py` UsageView, the three rows; `voices.py` VoiceBalance, ElevenLabs read with the
  key the settings hold at that moment, kept 60 s; `gemini_spend.py` GeminiSpend, the ledger and the dated price
  table). `game/voice/elevenlabs.py` `balance(key)`: GET /v1/user/subscription with `xi-api-key` (character_count,
  character_limit, next_character_count_reset_unix, tier: checked on elevenlabs.io's API reference on 2026-11-18).
  `game/dm/providers/base.py`: every provider takes `tally(name, model, input, output, cached)` and tells it each
  billed answer; `game/__main__.py` makes the brain with `partial(providers.make, tally=spend.count)`, so the DM's
  answers and Settings' Test are both counted. `game/server/http.py`: `GET /api/usage`, `serve(..., usage=)`.
  `game/config.py`: `GEMINI_SPEND` (default `~/.cache/ai-dm/gemini-spend.json`).
- Page: `web/js/ui/settings/usage.js` (the tab, Refresh), `usage-words.js` (the plain words, local times, money),
  `web/css/settings-usage.css`, linked in `web/index.html`. The tab stands between Voices and Keys.
- Tests: `tests/usage/` (ledger, voices row, view, wiring), `tests/server/test_http_usage.py` (host only, no key in
  the body), `tests/voice/test_elevenlabs_balance.py`, `tests/dm/test_providers_tally.py`,
  `tests/js/settings-usage.test.mjs` (rows, bars, words, local time in America/New_York, Refresh, guest).

Decided:
- **Who is the host** for the route is the table's own `is_host`, as for `/api/settings`; everyone else, a sent
  `X-Client: host` too, gets 403 and the usage object is never asked. No key or part of one leaves: the rows are
  numbers and our own words; ElevenLabs' and urllib's error texts are logged by kind only, never shown.
- **ElevenLabs failures are kept 60 s too**, so a key without the permission is not asked at every open. 401 and
  403 read "The ElevenLabs key may not read the account. On elevenlabs.io give the key the User permission to see
  this." (ElevenLabs' docs page does not name the permission; the User permission is what other tools report);
  any other failure "ElevenLabs did not answer. Try Refresh in a minute." A new key is read at once.
- **Gemini prices** from aistudio.google.com/docs/pricing read on 2026-11-18, standard paid tier, prompts under
  200k tokens, dated: gemini-3.8-flash and -3.6-flash double on 2027-01-01, gemini-4-carbon and -argon on
  2026-12-01, as the page says. Cached input at the cache rate (storage per hour is not counted). A model the
  table does not know is priced at the dearest rate in it: never under-counted. The ledger keeps 62 days.
- **Gemini has no bar** (nothing to measure against); `calls` is this UTC month's count. The link goes to
  `https://aistudio.google.com/usage` (Google's AI Studio usage page; it needs the host's Google sign-in).
- **Decisions** shows the decider's own count (the file when this run has no decider). With no decider the row
  says why: "No Cloudflare keys are set..." or "The decider is off for this run (DECIDE=off)...". The count is
  rounded to a tenth.
- **Times** are told in the screen's own time: "today at 02:00", "tomorrow at ...", "on 29 November at 09:22";
  the decisions row adds "(00:00 UTC)". Money: two decimals, "under $0.01" for less than a cent.

Seen on screen (2026-11-18, `recordings/usage/`, a muted headless screen on the test machine, game on port 8824, in the
lobby of a multiplayer game, Settings opened from the game menu):
- `01-host-usage-1440.png`: the host's six tabs; Decisions "8,207 of 9,000 neurons left today" (today's real count,
  794), Voices "312,638 of 340,000 characters left", Starter plan, starts again on 29 November at 09:22 (the
  screen's time), Gemini "About $0.00 today, $0.00 this month", 0 calls, the link. `02-host-usage-390.png` (a phone
  width: every row inside the panel, nothing cut off) and `03-host-usage-1024.png`.
- `04-guest-settings-1440.png`: the guest (guest.localhost) has Sound and Keys only, never asked for /api/usage;
  its own fetch of /api/usage answered 403.
- Two ElevenLabs subscription reads in all (one curl as the host, one when the tab opened). No speech, no Gemini.
- The host's body was checked against the four keys in the environment (first eight characters): none in it.

Open:
- The title's and the game menu's Settings line still reads "Sound, the Dungeon Master, voices and keys" (the menus'
  own text): it does not name Usage.
- Not looked at in play (the lobby only): the decider would have spent neurons in play and this run needed none.
