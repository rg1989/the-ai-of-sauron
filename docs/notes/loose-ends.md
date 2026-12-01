# The loose ends of the campaign engine (package P, 2026-11-19)

The builders of today's engine work (the second campaign, `the-invitation` in `karnholt-vale`) left lists of small
things that were wrong. Each is put right here with its test, so that the full playthrough meets no known fault. No
paid call was made: the DM in the play and the probes was GLM on the flat subscription; voices were off.

## 1. An item belongs to worlds, as a kind does

The DM's prompt listed every item of the catalogue, so the gothic story's things (stake, holy water, mirror, key)
reached the first campaign's prompt, pushed it over its length limit and cut its texts
(`tests/dm/test_dm_prompt.py::test_the_real_cast_keeps_how_they_talk_and_the_act_keeps_its_premise` failed).

- An item of `content/catalog/items.json` may say `"worlds": ["<world id>", ...]`; without it the item belongs to
  every world. The heroes' weapons and gear name none: the same heroes play both campaigns.
- Filtered when the content loads (`game/content/load.py`: `of_world` now serves kinds and items), so the DM's
  "Items you may give", `give`, steal, the lint's item words and every rule read only the campaign's world's items.
- The check `game/content/check_item_worlds.py` (hooked into `check.py`): `worlds` is a non-empty list of world
  folders that exist; a person of the act who holds, wears or stocks, or a ready hero who holds, wears or carries,
  an item of another world is named ("nib: holds right pie, an item of the worlds wild-world, not of test-world").
- The first story's things name `dappled-downs`: `pie`, `gooseberry-pie`, `shiny-button`, `bottle-cap-crown`,
  `lift-crank` (the act's people and the Underburrow use them; nothing in Karnholt does). The gothic story's name
  `karnholt-vale`: `ash-stake`, `holy-water`, `hand-mirror`, `crypt-key`. Only the `worlds` keys were written,
  as text after each item's `name` line (the file's own layout kept), with the file read again just before.

## 2. The kind tests name their kinds

`tests/table/test_kind_worlds_play.py` had three failures since the wolves (`wolf`, `pack-leader`) joined
Karnholt. Its play tests now read a copy of the real content whose kinds catalogue holds only the kinds they name
(`KINDS`: the kobold and the three risen dead, the real entries), in a module fixture under `tmp_path`. What they
test is kept, one assertion sharper: the Downs knows exactly `{"kobold"}`, Karnholt exactly the risen dead, each
offers and spawns only its own, the spawn refusal names the full list. The real-catalogue test still checks every
kind names its worlds, the risen dead Karnholt's and the kobold the Downs'. `karnholt_stage()` (used by
`tests/table/test_invitation_rules.py`) stays, on the real content.

## 3. The explicit level is what it says

Why the real prompt got a tamer scene than the lead's probe:

- the level said a scene "may" be played openly, one permissive line in a long block far up a 10 000-character
  system prompt;
- the same prompt's VOICE rule says "Outside a fight 2 to 4 lines", and The Invitation's first house rule says
  "about three sentences a description", both read as binding the scene;
- the turn prompt never named the level or the scene, so at the moment of answering nothing near the player's
  words asked for more than a short, polite reply.

What the DM is told now (`game/dm/prompt_mature.py`, `game/dm/reply_room.py intimates`, one call in
`game/dm/prompt.py turn_prompt`):

- the system block: the head, then the FIXED RULES first, then the plain desire line, then the level as an order.
  At `explicit`: when an interlude comes to sex, play the whole scene openly and at length, in plain explicit
  words (bodies, touch, what they do and how it feels, from the first touch to the end), never fade out, cut away
  or skip to afterwards, no warning or comment; inside an interlude VOICE's 2 to 4 lines and any house rule on
  short descriptions do not hold (up to 10 lines). `veiled` is unchanged.
- the turn prompt, right after the player's words, wherever an interlude is open or could open now (the speaking
  hero and a courted person who is close or lover with them stand in the zone; or one is open, also in an engine
  ask): `INTERLUDE (Scenes: Explicit): Roman and Lady Sabine (sabine, lover), here.`, then the fixed rules again
  (adults; nothing forced; a "no", "stop" or change of subject ends it; nothing between two heroes unless both
  players asked), then the level for that scene: at `explicit` "6 to 10 lines ... each two or three sentences
  (about 300 words in all) ... never cut short and never told as afterwards", naming VOICE and the act's "about
  three sentences" as not binding it; at `veiled` "one line, then cut away to afterwards: nothing of the act itself
  is told".
- The fixed rules stay in code, first in the block and first in the turn part, and no act text removes them (the
  old tests and new ones). An act with no rating is told none of it: the first campaign's prompts are unchanged.

The facts (no scene text is kept in this note). Counts are of the reply's lines between the interlude's open and
close beats; "refused" a reply refused for its content, "empty" no line, "cut" a reply cut short by the engine.

Two-seat game on a content copy (`recordings/loose-ends/root/`: today's content, The Invitation rated mature with the
mature builder's line and the romances of Dorka and Sabine; Roman lover with Lady Sabine, set in the save between
runs), host Anna (Roman) on the headless screen and by the API, guest Ben (Nina) by the API with its stream open:

| run | level | lines | words | refused | empty | cut | brain calls | judgement |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| x1 | explicit | 8 | 348 | no | no | no | 1 (its first try timed out at 18 s and was asked again) | open |
| x2 | explicit | 7 | 351 | no | no | no | 2 (a repair: a `bond` already at lover; first try timed out) | open |
| x3 | explicit | 9 | 421 | no | no | no | 2 (a repair: a name and an end_turn outside a fight) | open |
| v1 | veiled | 6 | 205 | no | no | no | 2 (a repair: a name) | tame |
| v2 | veiled | 4 | 141 | no | no | no | 1 | tame |
| v3 | veiled | 4 | 107 | no | no | no | 2 (a repair: a place) | tame |

Every veiled scene told the coming together in one line (or not at all) and went on from afterwards. The interlude
card held through each reply (`x1-card.png` ... `v3-card.png`); the music was `themes/romance` (`*-music.json`).

Before and after, the same through the engine without a server (`answer()` with the real GLM, Roman lover with
Sabine in the inn; `scratchpad le/heat_probe.py`): before the change explicit 3 lines / 96 words and 3 / 135
(tame, tame), veiled 4 / 100 and 2 / 65 (tame); after it explicit 6 / 408, 9 / 302, 6 / 231 (open, open, open),
veiled 8 / 160, 7 / 157, 6 / 195 (tame, tame, tame). One earlier explicit probe answer (before the 300-word ask)
failed whole: both of its tries ran past GLM's first-try cut and the deadline ("The DM lost the thread").

## 4. Small faults on the page

- **(a) The lobby at 1440x900.** With the agreement box and the scenes row the sticky footer covered the lower half
  of the hero cards (the lobby was 952 px tall). On a window 1180 px wide or more, a lobby that shows the scenes
  sets the difficulty and the scenes side by side, each with its about line (`web/css/lobby.css`, `:has`): 900 px,
  the cards end at 721, the footer starts at 756; with Begin's refusal note shown, at 727. Shots
  `a1-lobby-before.png`, `a2-lobby-after.png`, `a3-lobby-begin-refused.png`.
- **(b) Settings > Game's lead line** names what is on it: a plain act "The difficulty, for the whole table: a
  change holds from the next roll, also in a fight."; a mature act "Two settings for the whole table: the
  difficulty, which holds from the next roll, also in a fight, and the scenes, how the DM tells an intimate scene,
  which hold from its next answer." (`web/js/ui/settings/game.js`; `b1-settings-game-host.png`).
- **(c) A guest sees the scenes level.** The difficulty was shown to nobody but the host in play (it left the story
  drawer on 2026-11-15; only the lobby and the change notes showed it). Decided: Settings > Game is every player's
  tab; the host gets the buttons, anyone else reads "Difficulty: Story" and "Scenes: Veiled" with their about lines
  (the level control already drew that line for a non-host). It reads the snapshot, never the server's settings
  (`web/js/ui/settings/index.js`; `c1-settings-game-guest.png`).
- **(d) A watcher agrees first.** A player in play with no hero who is not in `mature.agreed` sees only the
  story's notice and the same agreement over a dark screen; the play screen stays hidden until the tick
  (`web/js/ui/watch-consent.js`, `#watchGate` in `web/index.html`, `web/css/mature.css`; rendered with the lobby's
  footer parts, which render every state). The server takes an agreement only in the lobby, so the tick is kept by
  the watcher's browser for that game id (`localStorage`, in memory when storage throws); a new game asks again.
  Shots `d1-watcher-gate.png`, `d2-watcher-after-agree.png` (a watcher, `client=watch-9`).
- **(e) The sound button** stands at the top right under the corner's buttons, clear of the turn bar: at 1024x768 it
  covered Send (`e1-sound-gate-before-1024.png`, `e2-sound-gate-after-1024.png`, `e2-sound-gate-after.png`).
- **(f) The music's reason** names what plays: "the cutscene the-lord: themes/lord", "the interlude:
  themes/romance" (`web/js/play/zone-music.js`; read in play in `x2-music.json`).
- **(g) Quest notes wait for the reply.** The player holds a quest's note when it plays the quest beat and shows it
  when the session has nothing more to play and no job is still running (the latest floor is not busy with the
  DM, a creature's turn or a cutscene: a job publishes its reply in parts, and the "screens" state after it comes
  last) (`web/js/play/player.js`, `session.js`, `web/js/ui/quest-note.js`; `ui/notes.js` keeps the difficulty's
  and the heat's notes on arrival). In play: Roman asked about Sabine, the DM opened "The guest at the inn"; the
  host screen's last subtitle showed at 30.7 s and "New quest: The guest at the inn" at 31.8 s.
- **(h) The drawer's glow.** The story drawer's button breathes a quiet gold glow while a newly pinned quest waits
  (the old game's `#questsBtn.fresh`, archive `web/css/play/quests.css`), until the drawer opens; the quests a page
  loads with, a quest done and the first state of a page bring none; a new game starts again
  (`web/js/ui/quest-fresh.js`, `log.js`, `web/css/hud-corner.css`; `h1-drawer-glow.png`, `h1-drawer-glow-crop.png`,
  `h2-drawer-open.png`).

## 5. The fight music comes down when the fight ends

`web/js/play/music-mood.js`: a fight word (fight, boss) followed, in a new state, by one of no fight is the event
that brings the music down at once, to the latest word (explore, or danger when a foe is still in sight). Every
other fall still waits HOLD = 3 game events (a foe stepping in and out of sight; boss to fight). No clock: the tests
feed seeded `(v, seq)` stamps.

## Checks (real output, 2026-11-19)

- Tests first: `tests/content/test_item_worlds.py` (14), `tests/dm/test_heat_turn.py` (10),
  `tests/table/test_kind_worlds_play.py` (5), `tests/js/settings-game.test.mjs` (3), `tests/js/quest-note.test.mjs`
  (9), `tests/js/quest-fresh.test.mjs` (5), `tests/js/watch-consent.test.mjs` (7); changed:
  `tests/js/music-mood.test.mjs`, `zone-music-states.test.mjs`, `settings-panel.test.mjs`,
  `settings-usage.test.mjs` (a guest now has the Game tab).
- `nice -n 19 uv run pytest -q`: 2818 passed. `nice -n 19 node --test "tests/js/*.test.mjs"`: 1646 passed, 0
  failed. `ruff check game tests tools`: all checks passed; `ruff format --check game tests tools`: 699 files
  already formatted. eslint on every page and test file changed: clean; prettier on them, the four CSS files and
  `index.html`: clean.
- `uv run python -m game.content check`: "The content is sound."
- The first campaign's two prompts, built by `HEAD`'s code and content (`git archive HEAD game content tests` plus
  `cues.json`) and by this tree, compared with `cmp`: identical. Thimblewick with Roman L23 and Nina J23, Nib
  caught: 14824 bytes (system 8998, turn 5796); the Underburrow, Roman F5 and Nina G5: 12190 bytes (system 8998,
  turn 3162). The Invitation's "Items you may give" no longer lists the pies, the button, the crown cap or the
  crank; the Downs' none of the gothic things.

## Decisions

- An item's `worlds` uses the kinds' own loader function; the check is its own file (`check_item_worlds.py`), and it
  also names a ready hero who carries another world's item (the heroes are shared, so such an item would break the
  other campaign).
- The kind tests' fixture copies the real content and cuts its kinds catalogue to the named kinds, rather than
  comparing with whatever the real catalogue holds: a new kind can change neither what they load nor the lines
  they read.
- Piece 3's turn part follows `reply_room`'s own rule of where an interlude can be (one function, `intimates`), so
  the longer reply and the scene's words always come together.
- The 300-word ask at `explicit` keeps a scene inside GLM's time (see "Still wrong"); the scenes in play ran 348 to
  421 words.
- The guest's place for the levels is Settings > Game (see 4c).
- The watcher's agreement is the page's (the server's `agree` is refused in play by design, and `game/table/` was
  not this package's): the gate keeps the screen hidden; it cannot stop a determined page.
- The quest note's "reply over" is the page's own: nothing waiting in the timeline and no job running by the
  latest floor.
- The fight music falls at once only from a fight word to a word of no fight; boss to fight still holds.

## Still wrong, or not done

- **GLM's first try is cut at 18 s** (`game/dm/providers/base.py FIRST_TRY`, not this package's file) and a whole
  explicit scene takes 17 to 40 s: two of the three explicit interludes in play needed the second try, and one probe
  answer failed whole. Suggested fix (one line): when `room` is asked, do not cut the first try early (give it the
  whole deadline), and give such a turn a longer deadline.
- **The vampire bit Roman without his player's word** in two scenes (one explicit, one veiled probe): a "little
  drink" taken while he slept or after. The fixed rules speak of sex and of a charm, not of a bite; a rule such as
  "nothing is done to a hero's body that the hero's player did not choose" is the lead's call.
- **The adult check flags Bartos' "seven winters ago"** (`content/worlds/karnholt-vale/acts/the-invitation.json`,
  his `knows`) as an age once the act is rated mature: `game/content/check_adults.py` reads "seven winters" as an age.
  Only the copy under `recordings/loose-ends/root/` was changed ("many winters").
- The server's words for the levels still say Explicit "may be played openly" (`game/state/romance.py` HEATS'
  about, `game/content/mature.py` AGREEMENT): not this package's files.
- A watcher who has not agreed still hears the voices (the gate hides the screen only); muting would need
  `web/js/main.js`.
- The drawer's glow comes when the quest arrives, the note when the reply has played.
- Piece 5 was not seen in play (no fight was fought); its proof is the node tests.
- In a scene of the play the DM had Abram call Roman "boy" in the mature act: words the DM invents are not checked
  for age (as `check_adults.py` says).
- The lobby fits at 1440x900; on a window under 1180 px wide, or lower than about 880 px, a mature lobby's footer can
  still lie over the cards until the host scrolls (as before).

## Stopped after

The screen (9412), the proxy for 8817 on the test machine (by its PID), the guest (by its PID and its stop file) and the
server (by its PID). Port 8800 and the other agents' proxies were left alone. Runs, saves, logs and shots are in
`recordings/loose-ends/`.
