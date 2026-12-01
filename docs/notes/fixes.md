# Fixes, round 0 (2026-11-14)

The owner's list after the first live test game (`docs/feedback/2026-11-14-owner-on-the-board.md`). Each item: what
was wrong, what changed, how it was checked. Runs are in `recordings/fix-0/<run>/` (git-ignored): `a` is a full
two-screen slice with the looks below (VOICE=off, `tools/playthrough/looks.py`), `b` one screen after the last
changes, `g` and `g2` the voiced runs (bots, no screens). The board's own look (walls, doors, the
well's light, `board.hover`) is the board builder's (`docs/notes/board-polish.md`); this round uses it.

## A. Hover: one rule for everything a player can use or talk to

- Wrong: only the board's doors, ways out and objects lit up; figures and things on the ground did not, and no
  name showed anywhere.
- Changed: `web/js/board/figures/hover.js` (pure: the glow eases in over 140 ms; a mesh's own colours 1.42 times
  brighter plus a soft warm light of its own, the red flash of a hit kept), painted by `model-body.js paintMesh` on
  the figure and its props, and by `ground-items.js` on a thing lying there. `figures.hover(px, py) -> {kind:
  "figure" | "item", id, name}` (figure first, then the ground: a pie counts within 0.38 squares of its middle),
  `figures.itemHit` for `board.addPick`. `ui/board-view.js hoverAt` asks the figures first, then `board.hover`;
  when a figure or item is under the pointer the board's door light and hover square go dark. `ui/hover-text.js`
  (pure) gives the hint: "Talk to Maple" (a person or creature outside a fight), "Attack Nib" (a foe on my turn),
  "Heal Nina" (a heal chosen), "Pick up the pie" / "Walk over and pick up the pie" / "(walk next to it first)" in a
  fight, the board's own hint for doors, ways out and objects; a watching screen shows names only.
  `ui/hover-label.js`: one label by the pointer (name, hint in smaller type, `#hoverTip`, `css/hover.css`), a
  pointer cursor while a click does something, hidden while a drag moves the view.
- Clicks (`ui/clicks.js`): a thing on the ground posts the new `pick_up {seat, item}` (`game/table/commands.py`,
  route in `game/server/http.py`, contracts section 4): beside the hero it goes into a free hand (else the pack);
  outside a fight a hero farther off walks up first; in a fight it must lie beside (a free object interaction, the
  action stays). A person or creature outside a fight puts "<Name>, " in the text box and focuses it
  (`composer.startWords`). Before, a click on a foe outside a fight walked toward it.
- Checked: tests `tests/table/test_pick_up_command.py` (4), `tests/js/{hover-text,hover-label,figures-hover}`,
  `clicks` and `composer` extended. On screen (run `a`): `03-hover-professor-host.png` ("Professor Barnaby
  Quillfeather / Talk to ..."; `cmp-professor-glow.png` lit beside unlit), `03-hover-tower-door-host.png`,
  `03-hover-lectern-host.png`, `08-hover-attack-host.png` ("Nib / Attack Nib"), `14-hover-pie-host.png` ("pie /
  Walk over and pick up the pie"), `15-roman-clicks-the-pie-on-the-ground-host.png` (walk, pick up: Roman's card
  reads "quarterstaff · pie"), `16-hover-well-host.png`. Run `b` (one screen, after the last changes):
  `b/hover-professor.png` (no hover square under a lit figure), a click on the Professor left "Professor Barnaby
  Quillfeather, " in the focused text box.

## B. Camera keys

- Wrong: only Q and E (a 45-degree tap) existed.
- Changed: `web/js/board/keys.js` (new): W A S D held move the view the way the camera faces (0.35 of the camera's
  distance a second, about 8 squares at the opening zoom; two keys no faster than one); Q and E held past the
  250 ms tap keep turning at 75 degrees a second (the tap itself stays `controls.js`'s); nothing while typing or
  with a modifier; keys let go on blur. Hooked in `web/js/board/index.js` (one import and two lines), so the play
  screen and the dev pages that use `makeBoard` have it.
- Checked: `tests/js/board-keys.test.mjs` (8). On screen: `a/03-keys-after-w-and-e-guest.png` (first speeds: 0.7
  and 90 degrees a second: one second of W ran 10.5 squares to the map's edge, so both were lowered); run `b`: D
  held about a second moved the view 5.3 squares east, Q held about a second turned it 102 degrees
  (`b/keys-d-q.png`).

## C. A figure out of sight inside a building

- Wrong: the Professor's plate floated over the tower roof after the heroes left, and his silhouette showed
  through it.
- Changed: `game/content/buildings.py` reads a zone's buildings from its squares as the board does
  (`diorama/buildings.js`: shell squares, the rooms no walk from outside reaches, named rooms); a building is
  roofed when its kit recipe has a roof (Well Lane, a yard, is not). `Zone.buildings`. `game/rules/inside.py
  hidden(game, content)`: a non-hero in a roofed building no hero stands in. The snapshot marks it `"hidden": true`
  (contracts section 2); the BOARD says "inside Inkwell Tower, out of sight"; the lint refuses its lines ("X is
  inside Inkwell Tower: nobody outside sees or hears them; walk them out first or let a hero go in"). The board
  (`figures/sync-plan.js`, `roster.js`) takes a hidden figure off at once (no fade, no plate, no silhouette) and
  draws it again when the snapshot shows it; a walk cue brings a hidden figure out from its path's start.
- Checked: `tests/rules/test_inside.py` (6), `figures-sync-plan` (2 more). The Grand Pie in the Festival Tent is
  hidden too, as the board's roof hides it. On screen: run `a` after the heroes left the tower, the host screen had
  `{hidden: true, plate: none, clip: null}` for the Professor (not on the board), `08-hover-attack-host.png`: the
  tower shut, no plate over it. Not seen: a hidden figure walking out (the DM never walked him out).

## D. The DM over-reads

1. `game/dm/declares.py`: the old game's `declares_attack` (questions, "hit points", the idioms of "charge"), plus
   the hero's own attack and spell names ("Magic missile at Gorp!"). The attack act refuses a blow the player did
   not declare: "the player did not say they attack: answer their words as talk". `Ctx.said` carries the words.
   Tests: `tests/dm/test_declares.py` ("Oi! Drop those pies!" is talk).
2. `game/dm/lint_turns.py`: in a fight a line that calls a turn is refused ("Nina's turn", "your move", "yours to
   handle", "over to you", "what will you do", "what do Roman and Nina do?", "acts next"); outside a fight a choice
   for a named hero is fine. The prompt says "The screen shows turns". Tests: `tests/dm/test_dm_lint_turns.py`.
   Run `a` [115] "... what do Roman and Nina do?" in the fight got through the first pattern: widened.
3. `game/dm/turn.py`: in an engine ask (no player spoke) every act but an emote is dropped at once, malformed ones
   too, with no repair call. Run `a`: every "dm tell" took one brain call (3.3-5.3 s).
   Tests: `tests/dm/test_turn_engine_ask.py`; the old "engine ask that keeps adding acts fails" test now expects
   the drop.

## E. A newcomer walks in

`game/rules/walk_in.py`: the nearest door, way out or edge square by path to the newcomer's square; the spawn cue
carries the path (the board's `cue-leave.js spawn` already walks it), doors on the way open. Test in
`tests/table/test_stagehand_things.py` (Scratch beside Roman in Well Lane walks in from the tower door, I15). Not
seen on screen: the DM spawned nobody in runs `a`, `g`, `g2` (asked for a guide, it pointed at the toll kobolds).

## F. Watching

`game/table/players.py`: every snapshot (lobby and play) lists `players: [{id, name, online, host, watching}]`; a
player who gave no name has an empty name, never the client id. `ui/watchers.js`: the lobby reads "someone
(watching)", play shows "Watching: someone" at the top right (`#watchers`), a watching screen "You are watching".
Checked: `tests/table/test_table.py` (2), `tests/js/watchers.test.mjs`; on screen in every shot of run `a` (the
owner's spectator page).

## G. Voices (the first run with real voices)

Run `g`: `VOICE=kokoro tools/playthrough/server.sh g`, `tools/playthrough/voice_watch.py` (a watcher that fetches
every line's `/audio` the moment its beat comes, as a screen does, and times it: `g/voices.md`) and the bots with
`slice_bot.py --pace` (a bot reports a line heard only after its `ms`, as a screen playing it does). Pages muted,
no sound played. The Mac's load average was 13-20 (other agents' work).

- Every narrator and figure line got a WAV under `saves/<game>/audio/` (hero lines carry no audio, by design): 41
  voiced beats of 45 lines; 26 made by the time the bots finished, the rest still queued.
- Kokoro made speech at **0.41x real time** (26 lines: 18 s each on average to make; a 2.6 s line took 12.9 s, a
  23.4 s prologue 39.5 s). The queue fell behind from the first line: lines waited up to 229 s in it, so every
  `/audio` fetch timed out at 20 s (404) and the screens would have played every line as text.
- The beat's `ms` (the estimate) ran long: real lengths were 0.88 of it on average (0.65 to 1.05).
- The table lock is never held while a voice is made: the director only queues a line (`Speaker.submit`); Kokoro
  runs in the voice thread. New test `tests/table/test_voice_off_the_lock.py` (a command takes the lock in under
  1 s while a line is being made).
- Changed: `game/voice/kept.py` (new) keeps every made line by engine, voice spec, mood and words
  (`data/voice-cache/`); a line made once plays at once in every later game. At start the Speaker is given the act's
  fixed lines (prologue, opening, every cutscene line: 11 in the slice) and makes them while no line of a game waits
  (`Speaker.prepare`; a game's line always goes first). Each line logs its queue wait, making time, length and the
  estimate (`game.voice voice ...: queued, made in, ms long (estimate)`). `CHARS_PER_SECOND` 15 -> 16.5 (run `g`:
  real 0.88 of the estimate at 15; run `g2`: 1.07 of it at 17).
  Tests: `tests/voice/test_kept.py` (4), `test_speaker.py` (the log line).
- Run `g2` (the cache, the same bots): the 11 fixed lines were made in the lobby (2.6-28 s each); in the game the
  prologue, the opening and the sneeze lines came from kept clips (made in 0.01 s, `/audio` answered at once,
  `g2/voices.md`). The Mac was less loaded: live lines at 1.2x real time; queue wait median 3 s, worst 45 s; 37 of
  47 lines answered within the screens' 20 s, 10 later (all DM lines after long ones).
- Still wrong: on this loaded Mac Kokoro is slower than speech, so the DM's own lines fall behind in any long
  exchange; the old idle figure was 3.9x real time. Kokoro has not been timed on an idle Mac or on the hub. A
  long line still waits for its whole synthesis (no sentence split).

## H. docs/notes/wiring.md, "Still wrong" and "For the server"

- Far machine flakes: no fault or reload in run `a` (play.py still reloads a faulted screen). No change.
- The tower's flat orange doorway: the board builder's (now the lit room shows through the open door,
  `a/16-covered-yaw0-tilt26-host.png`).
- A plate over the roof of a closed building: fixed by C (`hidden`).
- "Who speaks" missed lines on a screen whose camera still eased: `play/holds.js` looks for a figure's speaking
  plate again at 0.9 s and 1.6 s when the first look (0.25 s) found none. Run `a` loaded its pages before the change:
  host 25 of 31, guest 29 of 31; the misses are lines under 0.25 s at `speed=6` and a hero's own line. Not seen
  again since.
- The unnamed third client: it is a watcher (likely the owner's spectator page); it now reads "someone (watching)"
  in the lobby and "Watching: someone" in play (F).
- break_it.py: not run again (the Mac's load; the voiced runs came first).
- "Gorp's ladle": not a lint hole. Gorp's model shows "a spoon and a ladle hanging from his belt" (his `looks`), so
  the lint lets the DM say it. No change.
- The well's squares: the zone now blocks I25-K27 under the well's set (the board builder's change); checked
  `walkable` round it: I24, J24, K24 free, the nine under the well blocked.
- The Professor inside the hankie heap: the board builder moved the heap off L11.
- Narration calling turns: fixed by D2.
- Also seen in run `g`: the toll kobolds' reply to Nina failed twice on "Fizzwick is posted and stays at their
  post" (the DM walked a posted figure in both tries), so the whole answer became the toast "The DM lost the
  thread". Not changed: the rule that an act still refused after the repair drops the answer is the design.

# Fixes, round 1 (2026-11-15)

A player played the slice on two screens and judged it (`recordings/play-1/`: `play-1-slice`, `play-1-break`,
`hand`). Each point: the evidence, what changed, how it was checked. Tests first; runs in `recordings/fix-1/<run>/`
(`s1` the scripted slice, `b1` break_it, both two screens, live GLM, VOICE=off). The board's own look
(`web/js/board/diorama/**`, ground, marks, light, pick, stage, camera, controls, loader, the zone files, the kit) is
the board builder's, whose second fix pass was still running all through this round: findings 7, 8, 9 and the board
side of 20 are left to it (below).

## Finding 1 (high): talking in a fight ended in "The DM lost the thread"

- Evidence: hand server.log 23:40:03, 23:40:34, 23:44:06, break_it 23:30:49: an act still refused after the repair
  ("Nib runs only on their own turn", "Roman is too far from Gorp", "Nib's hands are full") dropped the whole answer.
  The opening tell at 23:34:22 failed on "no JSON object in reply (Expecting ',' delimiter)" twice.
- Found: the repair round never showed the brain its own refused reply (`turn_prompt(previous=...)` existed but
  `Talk.ask` did not pass it), so the "repaired" reply was a fresh one with fresh mistakes.
- Changed: `game/dm/turn.py` passes the refused reply to the repair round; the REFUSED part says "An act that cannot
  be done: leave it out, and its lines with it" (`game/dm/prompt.py`). An act still refused after the repair now
  cuts the reply there (`game/dm/cut.py`): the steps before it stay, less the lines just before it that tell of the
  act's own figures (they may tell it as done), nothing after it; only when no line is left is the answer the toast.
  `game/dm/json_mend.py`: a double quote left unescaped inside a line (the "Expecting ',' delimiter" replies) and a
  comma before a closing bracket (seen live in fix-1) are mended instead of costing a second call or the answer; an
  unparsable reply now logs where it broke.
- Tests: `tests/dm/test_turn_cut.py` (3), `tests/dm/test_brain_quotes.py` (5); the old "a give refused twice takes
  its lines with it" tests still hold (their lines name the act's figures).
- Live (b1, two screens): both "talk instead of attacking" tries were answered in words ([61]-[67] the contract
  joke, [75]-[80] "pockets tragically pieless"), no toast in the whole run. By hand after b1, in the Underburrow
  fight, Nina sang Gorp a song: the DM befriended him (catch), he burst into pages, the fight ended, in one answer.

## Finding 2 (high) and acceptance 1-2: invented things voiced

- Checked each cited line against the content first. Not inventions: [38] Nib's clipboard, [322] Nib's waistcoat,
  [224] Fizzwick's sock-waistcoat, [95] Gorp's spoon, [55] Gorp's ladle, [80] Nina's lute (all in `looks`), [195] and
  [324] flower boxes (Thimblewick's `about`), [129] cages (the hat-cage set in Well Lane), [242] "little palm trees"
  (Roman's shirt). The finding is wrong on these.
- Real inventions, now refused (narrator lines; `game/dm/lint_living.py`, `game/dm/words_living.py`): a creature
  that is no kind and that no figure here shows ("a very indignant bee", b1's "startled sparrow"; "like a bee" and
  "no bee" pass); people of a crowd said to act here ("the villagers only wave and cheer", "heads peek from round
  doors"); a figure that fled, by its body ("Gorp's ears perk up"); a caught creature acting on ("shall Nib lead you
  on"; bursting and fluttering still pass). "beard", "moustache" join the things a figure must show ([39] Roman's
  beard).
- Checked against every narrator line of play-1, wiring and fix-0 (168 lines): the new rules flag exactly the bee and
  the sparrow.
- The BOARD now tells who is gone (`game/dm/board_gone.py`): "NOT HERE ANY MORE": a caught creature (pages home to
  Folio, gone for good), one that ran to another zone (not caught). Play-1 had Folio say twice that Gorp, who fled,
  came home to his pages.
- Tests: `tests/dm/test_dm_lint_living.py` (10), `tests/dm/test_board_gone.py` (4).

## Finding 3 (high): a dropped weapon could still be used

- Changed: `game/rules/armed.py`: a hero's weapon attack (its id is a catalogue weapon, or "<weapon>-thrown") needs
  that weapon in a hand or the pack; a held weapon that the sheet only throws can also stab (Roman holding Nina's
  dagger gets a melee "dagger"). Used by the snapshot's attack list (the attack bar), the rules (`resolve` refuses
  "Roman has no quarterstaff to hand.") and the stagehand. A hero's pack starts with the weapons of its inventory it
  does not hold (Roman: his dagger). Creatures keep their own attacks.
- Tests: `tests/rules/test_armed.py` (6). On screen (s1, 18): Roman's bar reads quarterstaff, dagger, fire bolt,
  magic missile.

## Finding 4 (high): a hostile in the Underburrow never attacked

- Found: a group that noticed the party stays in `game.noticed`; the pie thieves noticed it in Thimblewick, so in the
  Underburrow they never noticed again. And nothing looked for hostiles after an arrival.
- Changed: `game/rules/travel.py` clears `noticed` when the party arrives in a zone (a new zone is watched afresh);
  `game/table/jobs.py arrive` looks for hostiles after the arrival cutscene or line (`watch_now`). Then (seen in s1)
  Gorp, alone in the Underburrow, used his Thimblewick flee rule there and walked off toward "the well" by
  Thimblewick's squares: a flee rule now works only in the creature's own zone (`game/rules/tactics.py`); elsewhere
  it fights on.
- Tests: `tests/rules/test_travel.py` (watched afresh), `tests/table/test_creature_flee.py` (own zone),
  `tests/slice/test_slice.py`: Gorp attacks the party after the toll-gate scene (the fight test now ends at that
  scene). On screen: s1 [122] the fight opens on Gorp's turn after the scene.

## Finding 5 (high): the beaten party and the same fight again

- Changed: `game/table/creatures.py close_fight`: when every hero is down, the foes that have a flee route run off
  with what they hold (in Thimblewick: down the old well, where they wait in the Underburrow); the aftermath says so.
  The creature-turn ask says "Never reuse a line of LAST LINES" (break_it repeated [240]-[243] word for word).
- Balance not changed: the kobolds (+2, 1d3, 5 HP, AC 12) lost every fight the heroes fought with attacks in s1 and
  play-1; break_it's heroes went down because they talked, and talking failed (finding 1).
- Tests: `tests/table/test_party_beaten.py` (2).

## Finding 6 (high): narration against the board

- [155] "no toll booth, no bridge": the toll kobolds walked back out of sight; [246] "shall Nib lead you on": now
  refused by the lint (caught acting); [191] Gorp "home to my pages": the BOARD's gone list says he ran off, not
  caught. The turn prompt ends: "A line that tells an act as done comes after that act's step; a caught creature is
  gone at once" (also finding 18). [170] "backs toward the old well" and [201] "tucks himself under Nina's arm"
  (moves told but not made) are not caught by code: not fixed.

## Medium and low findings

- 10 (rings): `web/js/board/figures/health-arc.js`: only the party shows a health arc, in one warm white that is no
  side's colour; a foe or a neutral shows none. Test `tests/js/figures-health-arc.test.mjs`. Seen: s1 12-roll85.
- 11 (plates, tip, roll card): `web/js/board/figures/plate-crowd.js` (+ `labels.js settle`): a plate that would
  cover the body of a figure nearer the camera, or another plate, goes over its figure's head, else hides; the
  speaker's first. Test `tests/js/figures-plate-crowd.test.mjs` (5). Seen: s1 12-roll85 (Roman, Nina, Gorp in a
  column, every name readable). The hover tip sits above-right of the pointer (a figure's plate hangs at its feet);
  the roll card sits at the right side (`web/css/overlays.css`), not over the middle. Rings under the zone title:
  3D, not changed.
- 12 (waits): `floor.waiting` (contracts section 2): a screen still playing the answer reads "The answer is still
  playing." instead of its own name (`ui/composer.js`). The JSON mend saves the second call that four replies
  cost. Answers are still 4-9 s a call (the brain); not changed.
- 13 (well in a fight): the server refuses travel in a fight first, "Not while a fight is on: the party goes on
  together once it is over."; the screen asks no question in a fight; toasts stay 4.2 s (2.6 before).
- 14 (framing): the first turn of a fight looks at the middle of all its fighters (`ui/framing.js`).
- 15 (hover in the dark): a door, way out or object on never-seen ground (its square and those beside it unknown)
  is not lit or named (`ui/walkable.js knownThing`, `ui/board-view.js`).
- 16 (reload): the current fighter's ring and the camera on it wait for the board when it is not up yet
  (`ui/board-view.js view.turn`). The 17-19 s reload: not changed.
- 17: a hit does at least 1 damage (`game/rules/dice.py`). Opportunity attacks: not done (not cheap: reach
  tracking on every step of a walk in a fight).
- 18: the prompt rule above (act before the line that tells it).
- 19: another player's card reads "played by Nina" (`ui/party.js whoLine`); hovering another hero says "Walk over to
  Nina"; W A S D pan at 0.2 of the camera's distance a second (0.35 ran 6.7 squares a second).

## Seen on the two screens (fix-1)

- `s1` (scripted slice): 10 of 11 promises, as in play-1 (the toll kobolds walk back out of sight, unchanged).
  Roll card at the right (12-roll85), plates in a column readable, party card "played by Nina", Roman's attack bar
  from what he carries (18). It showed Gorp walking off by his Thimblewick flee rule in the Underburrow: fixed above.
- `b1` (break_it, after every fix but the trailing comma): no toast, no failed answer; leaving alone by the well in
  the fight refused with "Not while a fight is on..."; walking away works; the fight ended by Roman's staff, Gorp
  fled down the well and attacked the party in the Underburrow after the toll-gate scene ([252]-[265]). Who speaks:
  host 52 of 52, guest 51 of 52.
- Reloaded screens in the Underburrow fight (`h01-reload-*`): the cream ring on Nina, the current fighter, and the
  camera on the fight.
- The script itself: break_it said "I'm done" before attacking, so its attacks were refused 409 (wrong turn). It now
  attacks first (`tools/playthrough/break_it.py`).
- Not seen live: a hired guide. Asked twice in b1, the DM said nobody stands there and offered Folio; it spawned
  nobody (a choice, not an invention). The guide going down the well holds in `tests/slice/test_slice.py`.

## Left to the board builder (its files; its fix pass ran all through this round)

- 7 (hover light flat; the well's inviting glow), 8 (the Underburrow's shaft light: a pale disc, the floating blue
  mushroom, the flat crystal), 9 (the hankie heap, the well roof), 20 (a shut door's crack light, the tower door
  hover cut off by the composer): `web/js/board/diorama/**`, `marks.js`, `light.js`, the kit.
- New in fix-1: hovering the old well (s1) and the Underburrow ladder (`h03-hover-ladder-host`) shows no name:
  `dm.pick` there answers `{kind: "ground", name: "The ladder up to the old well"}`, so `board.hover`
  (`diorama/hints.js hintOf`) finds no way out. The square is known (checked on the page), so the fog filter of
  finding 15 is not the cause. In play-1 the well read "The old well / Go down the old well to the Underburrow".
- s1 step 3 and 12 failing node tests of `tests/js/board-*` (walls, doors, fog) came from the board builder's work in
  progress ("paintedLook is not defined" at the first zone load, then the page was loaded again).

# Fixes, round 2 (2026-11-15)

A player played the slice on two screens and judged it (`recordings/play-2/`: `play-2-slice`, `play-2-break`, `hand`).
Each point: the evidence, what changed, how it was checked. Tests first; the real two-screen game of this round is in
`recordings/fix-2/<run>/` (`s1`: the scripted slice, live GLM, VOICE=off, screens 9395 and 9396 on the far machine).
The board builder's third fix pass (`fix:3`) was still running all through this round, so its files (`diorama/**`,
ground, marks, light, pick, stage, camera, controls, loader, the zone files, the kit) were left alone: the owner's
door, well, floor, cutaway and Underburrow-light points stay with it (listed at the end).

## Finding 1 (high): the host's board went black after the Underburrow load

- Evidence: `play-2-slice/17-line118-host.png` to `18-line151-host.png`: the zone title read "The Underburrow" (so
  the zone load had finished and `onZone` had run), the canvas was black, nothing on the fault line. `stage.js` stops
  its frame loop on a frame that throws and on a lost WebGL context, and only logs it to the console; play.py never
  read the console, so the cause is not known for sure.
- Changed: `web/js/ui/board-watch.js` (new): a watchdog ticked once a second. It tells once when the board has drawn
  no frame for 6 s while the page is shown (`renderer.info.render.frame` did not move), when the canvas lost its
  WebGL context, or when the camera holds a value that is not a number. `board-view.js` wires it at start: the fault
  line says what happened ("The board stopped drawing. Loading the screen again...") and the page loads itself again
  after 1.5 s (the stream's hello brings the play state back), at most once in two minutes (sessionStorage), so a
  board that sticks at once never loops.
- Tests: `tests/js/board-watch.test.mjs` (5).

## Finding 2 (high): a capture told that did not happen

- Evidence: hand [113] "Nib ... collapses into a flutter of paper that flies home into Folio's pages" after a hit for
  4; Nib stood at 1/5 (h19).
- Changed: `game/dm/lint_shown.py` (new, narrator lines): a burst into pages or paper, a flight home, "re-shelved",
  told of a creature that still stands here, is refused ("Nib is not caught: tell a burst into pages only after a
  catch step for them"). The figure told is the one named nearest before the words in the same piece; a possessive
  ("Folio's pages flutter") or a pronoun in between tells of someone else. Folio's own line after it is a figure line
  (not linted); the repair round drops it with the narrator line it answered.
- Tests: `tests/dm/test_dm_lint_shown.py`. Over every narrator line of play-1, play-2, fix-0, fix-1 and wiring (436):
  the rule hits only real captures; all of those came after the catch (the engine catches at 0 HP before it asks).

## Finding 3 (high): the DM forgot the board after travel

- Evidence: hand [220]-[221] in the Underburrow: "Down the lane, a fat blueberry pie sits on a windowsill", "sneak up
  on Gorp" (caught in Thimblewick at [132]).
- Found: the BOARD's "NOT HERE ANY MORE" listed only creatures caught in the party's zone; and LAST LINES carried
  Thimblewick's lines with nothing to say they were said there.
- Changed: `game/dm/board_gone.py`: a caught creature is listed wherever it was caught. `Line.zone` (new, the party's
  zone when it was said; old saves read ""); `game/dm/prompt.py` marks a run of lines said in another zone "(back in
  Thimblewick, not here:)" and the lines after it "(here, in The Underburrow:)".
- Tests: `tests/dm/test_board_gone.py`, `tests/dm/test_dm_prompt.py`.

## Finding 4 (high) and acceptance 4: the turn bar showed a turn outside the shown fight

- Evidence: slice [118]-[122] (fight None, the toll-gate cutscene): bar "Your turn: Nina" / "Nina's turn"; hand
  h17: strip on Nib, bar "Your turn: Roman".
- Changed: `web/js/ui/turns.js barView(latest, shown, me)`: the bar shows a turn only while the shown state is in a
  fight. On the same fighter it is the newest turn with its controls (End turn, the action, the squares, the attacks:
  the server's newest state, as contracts section 3 says); while the screen still plays another fighter's turn it
  names that one, with no controls. `play/screen.js` paints the bar on both renders.
- Tests: `tests/js/turns.test.mjs` (4 more).

## Finding 5 (high): narration calls turns

- Evidence: slice [80], [94] "Roman, what now?" (during Nina's turn), [130] "Nina, Gorp is yours — fight, befriend or
  trick?", hand [73] "Roman, your quarterstaff is ready: strike Gorp, or try something cleverer?".
- Changed: `game/dm/lint_turns.py`: in a fight "what now", "<Name> is yours", and any question put to a hero by name
  (the hero's first name at the start of a piece, a comma, then a "?") are refused. "Nina, light as a leaf, slips
  past the barrel." still passes. Hand [143] came after the fight was over (fight None): a choice for a named hero is
  the DM's job there, so that one is not a finding.
- Tests: `tests/dm/test_dm_lint_turns.py` (3 calls and 2 passes more).

## Finding 6 (high): false health

- Evidence: hand [71] "Gorp looks wobbly already, one good whack from sleepy", [105] "one good knock from sleepy", at
  5/5.
- Changed: `game/dm/lint_shown.py`: a figure at full health told as hurt or nearly beaten (wobbly, battered,
  bruised, wounded, reeling, dazed, barely standing, last legs, nearly beaten, one good whack from...) is refused.
- Tests: `tests/dm/test_dm_lint_shown.py`. Over the 436 recorded narrator lines it flags none wrongly ("Nina, they are
  small, wobbly" is about the kobolds: the pronoun stops the search).

## Finding 7 (medium): the well's cursor, label and click disagreed

- Evidence: server.log 01:05:25 "cmd walk cell [9,24]" (the shaft, J25, under the well's stones, beside the way out
  J26) in a fight under a "no" cursor; outside a fight the shaft walked instead of asking (h33).
- Changed: `web/js/ui/clicks.js exitAt`: a click on a blocked square beside a way out is that way out: outside a
  fight it asks the question, in a fight it asks the server, which refuses with its reason (no walk). The hover there
  (`board-view.js`) is the way out too ("The old well / Go down the old well to the Underburrow", the go cursor;
  `ui/cells.js nameOfCell`), so cursor, label and click agree. The board's own light on the well under the pointer
  is the board builder's.
- Tests: `tests/js/clicks.test.mjs` (3), `tests/js/cells.test.mjs`.

## Finding 8 (medium) and 22 (low): the Professor on the tower roof, and talking from inside it

- Evidence: h25, h27, h29, h31 (a ghost with a plate on the roof); hand [152] (he reacts to the lane).
- Found: fix-0's "hidden" rule had been replaced by the fog of war, where a figure is in sight when its square is
  seen; through the tower's open door his square was seen, so he was sent, and drawn under the roof the board keeps
  on while no hero is inside.
- Changed: `game/rules/sight.py in_sight`: a figure in a roofed building that no hero stands in is not in sight (the
  board's own rule for the roof, `diorama/open.js`); so it is not in the snapshot, and the lint refuses its lines
  ("... is out of sight: walk them into sight first").
- Tests: `tests/rules/test_sight.py` (3).

## Finding 12 (medium): fighters framed under the strip

- Changed: `web/js/ui/board-view.js outside`: the camera frames a figure whose head is under the top band (zone title,
  strip: 130 px or 18 %) or whose feet are in the bottom band (subtitle, turn bar, text box: 240 px or 30 %), not
  only one off the canvas.

## Finding 13 (medium): the hover label over the subtitle

- Changed: `web/js/ui/hover-label.js`: the label keeps off every page part marked `data-keep-clear` (the subtitle's
  words, the strip, the zone title, the thinking mark): it goes to the other side of the pointer, else it hides. A
  thing that slides under a still pointer (the camera or a figure moved) gets the cursor but no label: the label
  names only what the pointer was moved onto.
- Tests: `tests/js/hover-label.test.mjs` (3).

## Finding 14 (medium): the spawned guide

- Evidence: hand [161] Peep walked in from the Inkwell Tower's door; [173] "Peep bounces to the well rope" with no
  walk.
- Changed: `game/rules/walk_in.py`: a newcomer never walks out of a roofed building's door (a yard's gate still
  counts). `game/dm/lint_near.py`: a figure said to move to a place ("bounces to the well rope", "scurries back to
  the old well") must stand near it after the steps before the line; a place is named in full or by its last word.
  "scurries toward", "squeaks to Roman" pass.
- Tests: `tests/rules/test_walk_in.py` (2), `tests/dm/test_dm_lint_near.py` (3).

## Finding 15 (medium): the toll kobolds and Gorp

- The walk back did happen in both runs: slice [125] and break's walk cue take Snikk, Fizzwick and Nubbin back to
  V20, V22, T23 in one beat (moving together). The check read Snikk's square from the last snapshot, where the fog of
  war no longer lists him once he is out of sight. `tools/playthrough/report.py` now reads the walk cue (both runs
  of play-2 then hold). The finding is wrong on this.
- Gorp caught by Nina's question to Snikk: Gorp's own trick way is "Ask him a question; he repeats the last word and
  gives the plan away", and he repeated "Bridge? Bridge!". That is the content working; Snikk not answering is the
  DM's choice of what to tell. Not changed.

## Finding 16 (medium): a 57 s answer

- Changed: `web/js/ui/hud.js thinkingWords`: the thinking mark says "The DM is still thinking" after 12 s and counts
  the seconds after 30 s. The answer's own time (4 brain calls: a check hop and repairs) is not changed.
- Tests: `tests/js/hud-thinking.test.mjs`.

## Low findings

- 17: the creature-turn ask now says "Each blow is made with what its fact names (claws are claws, not a ladle)"
  (`game/table/telling.py`, test `tests/table/test_telling.py`, written after the change). Vicious mockery as a
  Wisdom save: not done (a new roll kind across the rules, the stage, the roll card and the contracts; not cheap).
- 18 (the hankie heap): the board builder's (the kit); its new "crumple" heap landed during this round.
- 19: the lobby no longer shows "Two seats on one Mac" (`web/index.html`, `css/lobby.css`); a card names the sheet's
  own `race` when it has one ("half-elf"; the rules species stays elf): `game/table/setup.py`, test in
  `tests/table/test_table.py`.
- 20: the initiative strip has a dark panel behind it (`web/css/hud.css`).
- 21: a thing lying at a figure's feet wins the hover and the click when the pointer is on its own model
  (`board/figures/index.js` hover, `itemHit().onModel`, `ui/board-view.js figurePicker`). Not unit-tested (three.js).
- 23: the Professor is a friend (`acts/runaway-bestiary.json`): a green ring. The other townsfolk stay neutral.

## Found in this round

- The party could not come up the old well: "There is no room for the party in Thimblewick." The well's set now blocks
  I25-K27 (the zone file), and the Underburrow's ladder arrives at J26, in the middle of it, so the search for free
  squares started shut in. `game/rules/walk.py free_spots`: an arrival square shut in by a set is searched from the
  nearest open square, and the squares round the set come first. Test `tests/rules/test_walk.py`. Seen live: the
  party came up and stood round the well (`h03`).
- `game/dm/turn.py` now logs the first round's refusals ("repair: ..."): before, a two-call answer did not say why.

## Seen on the two screens (`recordings/fix-2/s1/`)

- The scripted slice: 11 of 11 promises (the walk back read from the walk cue). Who speaks: host 17 of 18, guest 23
  of 25 (the misses: Gorp's one line that came while the camera eased to him, and an empty Folio line). The host drew
  the Underburrow this time (`15-line107-host.png`); no reload, no fault.
- Acceptance 4: in the toll-gate cutscene (fight None on the shown state, [105]-[113]) neither screen shows a bar; from
  [114] strip and bar name the same fighter on both screens (moments files). `16-line131-host.png`: the strip on its
  dark panel, the fighters in the middle of the screen, "Nina's turn" under the subtitle.
- No narrator line in the fights called a turn (the fight lines of beats.jsonl); 0 lines dropped in the whole run.
- The Professor: `{'inSnapshot': False}` once the heroes left the tower; `h06-tower-from-lane-guest.png`: the shut
  tower's roof with no ghost and no plate on it. His ring is green (`03-hover-professor-host.png`).
- By hand after the run: a lost WebGL context on the guest (`WEBGL_lose_context`): the fault line said "The browser
  took the board's drawing away. Loading the screen again..." (`h01`), the page loaded itself again and drew the
  Underburrow (`h02`). The party travelled up the well; hovering the well's shaft (J25) on the host read "The old well
  / Go down the old well to the Underburrow" with the go cursor (`h03`), and a click there asked "Go down the old
  well? The whole party goes." with no walk (`h04`). Nina standing on a pie: the pie at her feet lit and read "Pie /
  Walk over and pick up the pie" (`h05`). A call for a guide: the DM spawned nobody this time (its choice).
- Not seen live: a stuck frame loop (the watchdog's "stopped" case; unit-tested), the hover label moved off a
  subtitle (unit-tested), a refusal of the new lints in a live answer (none was needed in this run).

## Left to the board builder (its files; its fix pass ran all through this round)

Doors (no hover light on a shut door, cracks, the front wall cut away with a hero inside, the flower through the
hinge), the well (no glow from within on hover, the flat pale-blue shaft, the hover square inside it, the lilac and
grey yard cobbles), the Underburrow's lights (the pale disc and cone of the shaft, the blurred crystal over the
subtitle, crystals through never-seen dark, the near-black room), the halftone cutaway, and walls (not measured).
Its fix pass ended at 01:48, after this round's screens were stopped: `docs/notes/board-polish.md` "Round 4" reports
the close camera's dither replaced by whole pieces, the well's glow from within under the pointer, small glow sources
(no pale discs, dark in the fog), the yard's cobbles relaid and the hankie heap; the shut door's crack light and the
cut front wall are not in it. Not checked by me on screen.

# Fixes, round 3 (2026-11-15)

A player played the slice on two screens and judged it (`recordings/play-3/`: `play-3-slice`, `play-3-break`, `hand`).
Each point: the evidence, what changed, how it was checked. Tests first; the real two-screen game of this round is in
`recordings/fix-3/<run>/` (`s1`: the scripted slice, live GLM, VOICE=off, screens 9395 and 9396 on the far machine).
The board workflow `wf_9623a8e0-8ac` was finished, but another board builder (`build:last-polish`, the owner's "the
Underburrow is slightly too dark") was editing `diorama/**`, the zone files and the kit all through this round
(files changed at 02:17). So the board's own files were left alone again: findings 7, 8, 9, 14, 18 stay with it.

## Finding 1 (high): a heal told that did not happen

- Evidence: hand [208]-[212]. Nina: "I cast healing word on Roman." The reply had no attack step (its step 4, Nib
  attacking, was cut); the narrator said "golden light stitches Roman back to his feet", Roman stayed down at 0 HP.
- Changed, in three steps (each found live in this round):
  1. `game/dm/lint_shown.py`: a narrator line that tells a heal ("back to his feet", "heals", "wounds close", "the
     scratches on his hand close up", "patched up", "stands up"...) is refused when no figure it names was healed in
     this answer: "Roman was not healed: tell a heal only after the attack step that heals them, or leave it out."
     The answer keeps every figure's hp from its start (`Ctx.hp_before`, set in `turn.py` only when a player spoke:
     after a click the engine has already healed, and its tell may say so). Outside an answer the lint checks only a
     figure still down.
  2. Live (`fix-3/s1`, Roman at 5 of 9, not down) the first version, down figures only, let "the scratches on his
     hand close up" through: hence step 1's hp check. Live (`fix-3/s2`) the repair then said only "Nina's lute hums a
     soft golden chord toward Roman!", used the action and ended the turn: no heal again.
  3. `game/dm/missed.py` (new): on the hero's own fight turn, when the player's words name one of the hero's own
     attacks (a sentence that does not ask) and exactly one figure standing here, and the reply used no action, the
     repair round is told the exact step: "Nina's player cast healing word at Roman, and the reply did not do it:
     send this step first, then tell what happens: {"do": {"act": "attack", "by": "nina", "target": "roman",
     "attack": "healing-word"}}". Live (`fix-3/s2/server.log` 03:00:58): the repair sent it, Roman went from 5 to 8
     HP, the line "warm light knits Roman's bruises" came after the heal.
- Tests: `tests/dm/test_dm_lint_shown.py` (wordings refused with a down hero; a heal told with `hp_before` needs a
  heal; "Nina heals Roman" after the heal passes), `tests/dm/test_turn_spells.py` (the repair is told the step, with
  and without a refused heal line; a spell only asked about needs nothing; an engine ask may tell the engine's heal).

## Finding 2 (high): an attack click on Nib became "pick up the pie"

- Evidence: slice step 12, server.log 01:53:04 `pick_up g1 refused 409`. The ray through Nib also hit the pie lying
  behind him, and any hit on a pie's own model won (`figures.itemHit().onModel`), whatever stood in front of it.
- Changed: `web/js/board/figures/pointed.js` (new, pure) decides between the figure and the thing under the pointer:
  a thing pointed at on its own model wins only when it is nearer along the ray than the figure, and in a fight
  never over a foe (the hover and the click agree: "Attack Nib"). `screen.js nearestAt` gives the figure's distance;
  `figures/index.js` hover and `itemHit` (now `wins`) use it; `ui/board-view.js figurePicker` reads `wins`.
- Tests: `tests/js/figures-pointed.test.mjs`.
- Also `tools/playthrough/play.py`: a screen step now reads the screen's red toasts one second after the click and
  lists each as "<who> screen refused the click: ..." in report.md (finding 20: step 12 said "checks: all held").

## Finding 10 (medium): a thing under my own hero; a click on a downed hero

- Evidence: hand [156]-[160] (Nina on her dagger: "Nina", the no cursor; picked up only by typing), server.log
  02:17:04 (a click at the downed Roman's figure point walked).
- Changed: `pointed.js`: my own hero standing on a thing gives the pointer to the thing (`ground.atCell`, new in
  `ground-items.js`): "Dagger / Pick up the dagger", the pickup cursor, a click picks it up. `stand.js topHeight`: a
  down figure's top is DOWN_TOP (0.35) of its height (`figure.js`), so its plate and its figure point sit on the body
  lying there, not in the air where its head was.
- Tests: `tests/js/figures-pointed.test.mjs`, `tests/js/figures-stand.test.mjs`.

## Finding 3 (medium): Gorp caught by a casual question

- Evidence: slice [172]-[176] ("How much to cross your bridge?"), break [51]-[57] ("Why steal pies?").
- Why: the act itself said so. Gorp's trick way was "Ask him a question; he repeats the last word and gives the plan
  away", so the DM did what the content asked. The finding is right that it is too cheap.
- Changed: `content/.../runaway-bestiary.json` Gorp's trick: "Lead him into a sentence that gives Nib's plan away (he
  repeats the last word): a plain question, a greeting or a price is not a trick." `game/dm/prompt.py` ABSOLUTE: "A
  hero doing a creature's WAY on purpose catches it in that same reply; plain talk is not a way." (The prompt is
  8,990 of 9,000 characters and keeps "sneezed", "synergy", "dramatic reading".)
- Not testable by code (the brain's judgement); the content check and the prompt tests pass.

## Finding 4 (medium): the catch told twice

- Evidence: slice [177]-[185]: the reply told the catch, then the aftermath ask ("The fight is over. Gorp was caught")
  had it told again, pie line and Folio's "Page one hundred and twelve, filed!" both twice.
- Changed: `game/table/jobs.py settle` passes `already_told` when the fight ended by the hero's own answer;
  `creatures.finish_if_over` / `close_fight` / `telling.aftermath(how, already_told)` then ask: "LAST LINES already
  told it: never tell it again or echo a line of them. Say one short line that ends on a choice for the heroes."
  A fight ended by a blow keeps the two-line aftermath.
- Tests: `tests/table/test_fight_end_told.py`.

## Finding 5 (medium): a hostile asks, then strikes before anyone can answer

- Evidence: slice [32] "So, elf — fork or parley?", break [69], hand [51] "Unless you have a better offer...".
- Changed: `game/dm/lint_turns.py foe_question_problems` (called from `lint.py`): in a fight a foe's line with a
  question is refused: "Nib cannot wait for an answer in a fight (its turn comes next): no question; a shout, a boast
  or a demand instead." `telling.noticed` (a fight that starts): "They strike at once: no question and no offer to
  talk, nobody can answer before the blows." Outside a fight a foe may ask.
- Tests: `tests/dm/test_dm_lint_turns.py`, `tests/table/test_telling.py`.

## Finding 6 (medium): my hero off screen on my own turn

- Evidence: hand h07, h11, slice 07: the turn came to Nina, then a creature's line moved the camera to the creature.
- Changed: `web/js/ui/framing.js keepMine`: on my own turn another figure's aim keeps my hero in the frame: both are
  framed (the camera goes to the middle of the two when either is off the clear part of the screen) when they are
  within 10 squares, else the camera stays on my hero. `ui/board-view.js look` checks every framed figure.
- Tests: `tests/js/framing.test.mjs`.

## Finding 11 (medium): narration against the board

- Changed, each with tests: `lint_near.py`: a figure told heading toward a named place it stands at (within 2
  squares) is refused ("Gorp backs toward Well Lane" in Well Lane, slice [124]; "dash back toward the tower" while
  inside it, hand [106]). `lint_shown.py`: the heroes told alone while a foe stands in sight is refused ("leaving the
  heroes alone" with Gorp there, slice [150]; also "leaving the two of you in the glittering dark" and "on their own",
  `fix-3/s1` [145], while Gorp stood by the ladder and then attacked). The toll-gate cutscene's beat in the act said
  "the heroes are on their own in the glittering dark"; it now says "the heroes choose in the glittering dark" (Gorp
  may have fled down there). Tests in `test_dm_lint_near.py`, `test_dm_lint_shown.py`.
- Not done: "floorboards" in a stone room, a "doorstep" in the open lane, "the lane" in the mine, the "pigeon-shaped
  page that was never there". Each needs a vocabulary of materials and of another zone's scenery that the lint does
  not have; a list of words would refuse right lines too ("the lane goes quiet" was the only wrong word in [254]).
  "The lane falls quiet" outside a fight stays allowed on purpose (two older tests use it).

## Finding 12 (medium): slow answers

- Changed: `game/dm/brain.py FIRST_TRY` 18 s: the first attempt of a brain call is cut there and tried again with the
  rest of the 45 s deadline (break: one call took 43.3 s; most take 4-9 s). Test in `tests/dm/test_dm_brain.py`.
- Not changed: an answer of several calls (a check hop, a repair) still adds up; the well travel (53 s) is a walk-up,
  the travel and the arrival cutscene's lines.

## Low findings

- 15: hovering my own hero shows no label (its plate names it: "Roman" twice): `ui/hover-text.js`, test changed in
  `tests/js/hover-text.test.mjs` (it said my own hero shows its name). The plates of others beside the label: not
  changed.
- 16: a second End turn press in the same turn asks nothing (`ui/turnbar.js`, keyed by round and fighter; test in
  `turnbar.test.mjs`). Heal has its own cursor and icon, a gold heart with a plus drawn in code
  (`tools/playthrough/draw_heal_cursor.py` -> `web/img/cursors/heal.png`, `heal-48.png`; no paid generation; test in
  `cursors.test.mjs`). In a fight a way out reads "Not while a fight is on" beside the no icon (`hover-text.js`).
- 17: `game/dm/tidy.py` (new): a say's text loses an unmatched bracket ("fee!)") and a line that breaks off on a dash
  ends at its last whole sentence, or with a full stop; `reply.parse` applies it. Tests `tests/dm/test_tidy.py`.
- 19: a down hero's turn passed over is said: "Roman is down, knocked silly, and misses the turn." (`rules/fight.py
  end_turn(passed)`, `table/stagehand.py end_turn`; test in `tests/table/test_stagehand.py`).
- Acceptance "hover glow for everything usable": a hovered thing on the ground also gets one small warm lamp just over
  it that lights the ground round it (`figures/ground-items.js`; one light made once, so no shader is built on a
  hover). h20: the pie's own lift in brightness could not be seen at that size.
- 13 (plates stacking, figures overlapping): not done (the plate crowding in `labels.js`/`plate-crowd.js` and the
  figures' spacing in a square need a look of their own; not cheap).
- 20: the far machine's model fetch retries: not mine to fix (the eye proxy; no board fault came of it). The report
  part is fixed (above).
- 21 (no AC or HP numbers): not changed. The prompt says "Never say numbers, DCs, HP, dice" on purpose (SPEC: a
  storybook voice; the health arc and the roll cards show the numbers on screen).

## Seen on the two screens (`recordings/fix-3/`)

- `s1` and `s2`, the scripted slice (live GLM, VOICE=off): 11 of 11 promises both times, no reload, no fault. Who
  speaks: s1 host and guest 29 of 30 each (both missed [30], a narrator-like line marked as Gorp's); s2 26 of 26.
- Finding 5: no fight start asked a question in s1 or s2 ([28]-[31] "...and lunge!", [29]-[31] "...then grin and
  charge."). The new lint fired twice live and the repair turned Gorp's question into a shout (s1 server.log 02:41:15,
  s2 02:54:27).
- Finding 3: "Hello! How much to cross your bridge?" no longer caught Gorp (s1 [162]-[166], s2 [158]-[161]): he
  answered and the fight went on.
- Finding 6: `s1/07-turn-bar-both-screens-guest.png`, `09-line68-guest.png`: on Nina's turn Nina, Roman, Nib and Gorp
  all in the middle of the guest screen while Nib and Gorp spoke.
- Finding 2: s1 step 12 and s2 step 12 (an attack from the attack bar, a click on Nib with pies on the ground): the
  attack rolled both times, no pick-up, no red toast (the new toast check would have listed one).
- Finding 16: `h01-double-end-host.png`: End turn pressed twice: one end_turn in the server log, no toast.
  `h02-heal-hover-guest.png`: healing word chosen, the pointer on Roman: label "Roman / Heal Roman", cursor
  `url("/img/cursors/heal.png") 16 16`.
- Hover glow: `s1/15-hover-pie-host.png`: the hovered pie (left) is brighter than the two others, with a faint warm
  pool on the ground.
- Finding 1: above (s2, by HTTP as the guest).
- Not seen live: a downed hero's turn (nobody went down), the catch told once after a fight won by words (both runs
  ended by a blow and a flight), Nina picking up a thing at her own feet by a click, a cut first brain call.

## Left to the board builder (its files; `build:last-polish` was editing them all through this round)

7 (the well's hover: a pale disc and a square outline in the shaft, the roof a flat black box), 8 (the shut door: a
flat grey slab, an outline drawn on top, no crack light), 9 (the Underburrow: the pale disc and cone of the shaft, the
unlit purple crystal, the ladder across the floor, flat planks, the black screen), 14 (never-seen ground only dim),
18 (the hankie heap). The acceptance items "doors", "the well glows from within" and "Underburrow lights" are these.

# Join stage (2026-11-15)

The list of the join stage: a heal shown, nothing happening without a picture, voices sentence by sentence, the walk
square, the ground-painting check, a page that failed to load, hiring a guide, the lobby, then a two-screen play.
The board builder was editing `web/js/board/diorama/**`, the board's own modules, the kit and the zones' look parts
all through this stage, so none of those were touched. Hand looks and runs are in `recordings/join/`.

## 1. A heal is shown

- Owner, 02:40: "healing effects have no graphical visualization". A heal was a plain `state` beat (`what: heal`).
- Now a cue (`game/table/stage_attack.py CUE_OF`): `{"cue": "heal", "who", "by", "amount", "use", "rose", "state"}`
  after the healer's `attack` cue (the cast and its bolt). `rose` comes from the rules (`game/rules/spells.py heal`:
  the figure was down). A hero beaten to 0 HP is a `down` cue (was a state beat).
- Board (`web/js/board/figures/`): `heal-looks.js` is the light: an open sleeve round the body (radius of the base
  ring, gathering toward the head), a small shader that lights a band rising from the base ring to over the head
  and fading (1.2 s; 1.7 s for a downed figure, so the light rises with it as it gets up), brightest at the
  sleeve's edges as seen and soft at the very edge (no drawn line), faded at its top and foot; it tests depth, so
  the body hides its back half and it wraps the figure. A lamp of the effects' pool rises with the band and lights
  the model itself gold-green; a few small motes drift up. `numbers.js` floats a green "+N" (a hit: a red "-N")
  from over the head, HTML like the name plates, sized and lifted by the distance. `cue-life.js heal`: the health
  arc fills as the light passes (`f.hpShown`, read by `figure.js`), and a downed figure gets up (its fall played
  back, or its slump undone) as the light reaches it. Shaders are built at start (`warm-up.js`).
- Decided: one module for the numbers of hits and heals (a hit showed no number before). The heal's colours are
  added to the scene, so by day the light is softer than in the dark; at play distance by day it reads mostly by the
  lamp on the figure and the number (`heal-day-host.png`).
- Seen (`recordings/join/`): dev page close up `heal3-close-300.png`, `heal3-close-650.png`, a downed figure
  `rise-close-1100.png`, play distance `heal-row-420.png`; in the game by day (Nina heals herself, both screens at
  the same beat) `heal-day-host.png`, `heal-day-guest.png`; in the dark Underburrow (Roman hurt)
  `heal-dark-450-host.png` / `-guest.png`, and Roman down, healed, getting up in the light, both screens frozen
  650 ms into the same cue: `rise2-dark-650-host.png`, `rise2-dark-650-guest.png`. The hit's "-2"
  `hit-number-close.png`.
- Tests: `tests/table/test_stagehand_attack.py` (the heal cue, a downed hero rises, a hit carries its damage, the
  down cue), `tests/js/figures-heal.test.mjs` (the light's rise and fade, the arc filling, the numbers).

## 2. Nothing happens without a picture

- One list, `web/js/board/figures/cues.json`: `cues` (each with what the board shows) and `quiet` (each with its
  reason). Python reads it in `game/table/cue_names.py`; the stagehand refuses at run time a cue not in the list and
  a state beat whose `what` is not quiet (`Stagehand.record`, `stage_attack._cue`). The board's `cue-rules.js CUES`
  and `cues.js CUE_NAMES` (the handlers) must equal the list.
- Tests: `tests/table/test_cue_names.py` scans `game/` for every `cue("...")` and every `record("state", what=...)`
  and checks them against the list, and checks that every event the rules tell (`told(("...", ...))` in
  `game/rules/`) has its cue in `stage_attack.CUE_OF`; `tests/js/figures-cue-names.test.mjs` fails for a cue of the
  list with no handler. Quiet: `action_used`, `fight_over`, `noticed`, `zone_open`.
- Found and given a cue: `heal` (was a state beat), `down` (was a state beat: the fall showed only by the sync),
  `join_party` (was a state beat: the ring turned green with no sign; now a nod, the ring turns as it nods) and
  `leave_party` (a wave).

| event (rules) or act | cue | what the board shows |
|---|---|---|
| attack: `step` (walk into reach) | `walk` | the attacker walks its path |
| attack: the blow | `attack` | the move of the attack's `use` (a slash, a stab, a smash, an arrow, a thrown pie, a spell's bolt) |
| attack: `hit` | `hit` | a flinch, a red flash, sparks, a red "-N" over the head |
| attack: `miss` | `miss` | a swish past the target, a dodge |
| attack: `drop` (a creature hit) | `drop` | the prop leaves the hand and falls onto the square |
| attack / catch: `caught` | `burst` | it drops all, bursts into pages that fly to Folio, leaves the board |
| attack: `down` (a hero at 0 HP) | `down` | the figure falls and lies there |
| spells: `heal` | `heal` | the gold-green light, motes, "+N", the arc fills; a downed figure gets up |
| tactics: walk / attack / flee | `walk` / as attack / `flee` | as above; a flee runs the path and dives into the exit |
| act `walk` (one or several) | `walk` (`moves`) | they walk together |
| act `spawn` | `spawn` | the newcomer walks in from the nearest door, way out or edge |
| act `give` | `give` (`pick_up` from the ground) | the prop is handed over in an arc |
| act `drop` / `pick_up` | `drop` / `pick_up` | it falls to the square / rises into the hand |
| act `attack` | `turn` (a fight it opens), roll, `attack`, `hit`/`miss`/`heal`, `drop`, `burst`, `down` | as above |
| act `check` | roll beat | the roll card (no figure changes) |
| act `fight` | `turn` | the current fighter's ring, the initiative strip |
| act `catch` | `drop` each, `burst` | as above |
| act `flee` | `flee` (`walk` when short of its flee square) | as above |
| act `join_party` / `leave_party` | `join_party` / `leave_party` | a nod and the ring turns green / a wave |
| act `travel` | `travel` | the party fades out through the way out; the new zone loads |
| act `emote` | `emote` | the emote's clip or figurine move |
| act `end_turn` | `turn` (a down hero passed over: a narrator line) | the ring moves on |
| the fight ends | state `fight_over` (quiet) | the ring and the strip go with the state |

## 3. Voices sentence by sentence

- `game/voice/clips.py split`: after `. ! ? ... …` and a space (not before a small letter: "noon... and" goes on),
  pieces joined until a clip has 60 characters or more, a tail under 30 joins the clip before. `Speaker.submit_clips`
  queues the clips in order (`<seq>.wav`, `<seq>-1.wav`, ...); the whisper choice is made once per line; the kept
  clips of the fixed lines are kept clip by clip, so they are found again. `publish._voice`: the beat carries
  `audio` (the first clip), `clips`, `ms` = the sum of the clips' estimates. `/audio/<game>/<seq>-<n>.wav` served.
- Screen: `web/js/play/clips.js playClips` fetches every clip at once and starts each on the Web Audio clock exactly
  where the one before ends (no gap, no click); a later clip that is late starts when it comes, one that is lost is
  left out, with no fault. `audio.js` makes the AudioContext on the first click and uses it when it runs; else the
  `<audio>` element plays the clips one after the other.
- `VOICE_CLIPS=off` (config) voices a line as one file: only to measure against.

## 4. The walk square under things

- The board drew its walk square on every square the pointer's ray reached the ground at, unless the board itself
  found a door, way out or object there (`web/js/board/index.js hoverOf`): pointing at a door's ground, the well's
  stones or a figure's feet drew it. Now the play screen decides alone: `ui/board-view.js` makes the board with
  `hover: false` (its own square is off) and sets the square from `ui/walkable.js walkSquare(found, zone)`: only
  plain ground a hero can walk to, never a figure, a thing, a door, a way out or a named object, nor the ground of
  their own squares. `dm.square()` (play/probe.js) reads it.
- Seen (`recordings/join/hand1`, the tower): the door "Open the Inkwell Tower's door" square null; ground [9, 12]
  square [9, 12]; the Professor, square null; the lectern, square null (`hover-door-host.png`).
- Tests: `tests/js/walk-square.test.mjs`.

## 5. The ground-painting check

- `game/content/check.py ground_files`: for every zone, the file `content/kit/index.json` names under
  `grounds.<zone>.file` (what `diorama/kit-files.js groundUrl` loads) must be under `art/kit/`; a zone with no entry
  is a problem too (the board throws for it). The old check looked for `art/kit/grounds/<zone>.jpg`, and only for
  zones with a recipe (LESSONS R7). At the time thimblewick-r9.jpg and underburrow-r2.jpg (the board builder has
  since moved the index to thimblewick-r10.jpg and underburrow-r3.jpg; the check reads the index, so it follows),
  all there; "The content is sound."
- Decided: `python -m game.content new zone <id>` now lists the ground painting under "Fill in:" (the test said it
  passed the check; a new zone without a painting would not load on the board).
- Tests: `tests/content/test_check.py` (3), the fixture tree has a kit index with grounds.

## 6. A page that failed to load says so

- `web/index.html`: an inline script (it runs when every module fails) listens for a script that does not load (the
  module, or a module it imports: the browser fires `error` at the `<script>`), and for any error before
  `main.js` sets `window.dmLoaded`; and a page not loaded after 30 s. It says "The game did not load (...)" with a
  Reload button in `#fault`, and loads the page again once. It keeps the board watchdog's mark
  (`sessionStorage "board-reloaded"`, two minutes), so the two never reload in a loop: after a reload by either,
  the other only offers Reload.
- Seen: a page whose module was missing, then one whose import was missing (dev pages made for the look and
  removed): "Loading it again...", one reload, then only Reload (`load-fault.png`, `load-fault-dep.png`).
- Tests: `tests/js/load-fault.test.mjs` runs the inline script in a sandbox.

## 7. Hiring a guide

- Why the DM stopped spawning: nothing asked it to. The prompt says "Anyone new only with spawn" and "someone a
  player invents is not there: say so kindly, or spawn it"; in play-3 the DM took the first way three times ("A
  guide? Alas, none in sight", break [84], [91]-[94]). The act's doc for spawn says what it is, not when. The prompt
  is at 8,990 of 9,000 characters, and a rule only in the prompt does not hold (LESSONS O4).
- `game/dm/hiring.py missed_hire` (called in `turn.py` beside `missed_blow`): outside a fight, when the player's
  words ask for a guide, a helper, a porter, an escort or someone to hire, and nobody new stands here and the reply
  spawned nobody, the repair round is told the exact spawn step (a spawnable kind, a free name such as Peep, beside
  the hero who asked, neutral) and to let them answer and offer to come along; when a newcomer stands here and the
  words hire them ("join", "come with", "be our guide"...), and the reply did not take them on, it is told the
  join_party step. A guide already with the party asks for nothing more.
- Tests: `tests/dm/test_turn_hiring.py` (5).

## 8. The lobby

- The developer line ("Two seats on one Mac: ...") was already gone (removed in e04b54b), and Roman's card already
  says "half-elf wizard" (`setup.lobby_heroes` reads the sheet's race): seen on both lobbies (`lobby-host.png`,
  `lobby-guest.png`).
- Added: the host on this computer (localhost) gets one plain invitation under the cards, "Second player on this
  computer? Open http://guest.localhost:8800 in another window."; a guest and a page behind the hub see none
  (`ui/lobby.js invitation`, `tests/js/lobby.test.mjs`).

## 9. Played on two screens (`recordings/join/`)

- `s1`, the scripted slice (live GLM, VOICE=off, screens 9395 and 9396 on the far machine): 11 of 11 promises held,
  "who speaks" 26 of 26 on each screen, the checks of section 8 all held (same v and fighter on both screens, every
  speaker on the board, no fight outside a fight), no red toast, no "lost the thread".
- `b1`, break_it: 9 of 11 (the two left are the slice's own steps break_it never takes, as in play-3), the checks
  all held, "who speaks" 37 of 38 on each screen: [38] Gorp's line was marked, but the moment was read when the
  subtitle had already moved on to [39] (the speed=6 race of fix-3 s1 [30]). The kobold in the bush was not there,
  talking and befriending ran in the fight, and Peep was spawned at the first ask, joined at "will you join us as
  our guide" and stood in the Underburrow with the party ("Hired guide with the party in underburrow: Peep").
- The bot runs of item 3 (`voice-before-bot`, `voice-after-bot`): 11 of 11 each; in the second (with the hire step
  added to `slice_bot`) Peep was spawned by the repair round (server.log 04:00:56), joined and travelled
  ([152] join_party, [158] travel roman, nina, folio, peep). So the guide walked in, joined and went down the well
  twice live (after-bot and b1), and was spawned at the ask a third time (before-bot, which did not hire).
- Acceptance, the seven: 1 (spawned guide, joined, down the well: b1, after-bot), 2 and 3 (s1: the pie dropped on a
  hit, the catch burst, Nib fled down the well), 4 (s1: turns, End turn, "I pass my turn"), 5 (the party with Folio
  and Peep arrived together and the toll-gate cutscene played), 6 (`s1/13-covered-yaw0-tilt26-guest.png`: Roman and
  Nina as their own blue silhouettes behind the well), 7 (who speaks above): held.
- A slip of mine: once, stopping my own voice watcher, I ran `pkill -f` with a pattern that matched only that
  process (03:45), against the rule; after that I stopped processes by pid only.

## For the board builder

Nothing needed from your files in this stage: the walk square is decided in `ui/board-view.js` (it makes the board
with `hover: false`); the heal and the numbers are in `board/figures/`. Seen in passing, not changed: in the
Underburrow Folio (a flier) is drawn over Gorp's ring while its own ring at [4, 9] is empty from the host's usual
camera (`recordings/join/before-rise-host.png`): the flier's height, or the two standing too close; worth a look with
the plate crowding (fix-3 low 13).

# Join stage, fix round (2026-11-15)

The critic's verdict on the join stage: mostly holds, one high finding and five medium ones. Each is fixed below,
tests first; hand looks are in `recordings/join/fix/`. The board builder was editing its own files all through
this round; nothing of theirs was touched (their part is under "For the board builder").

## Finding 1 (high): a last clip lost after the one before had ended hung the line

- `web/js/play/clips.js`: each source notes its own end when it is scheduled (not only the last one after every
  clip has come); when every clip is in, the line ends at once if its last scheduled clip has already played, else
  when it ends, and at the latest 4 s after the clock should have reached its end (a context that stopped running
  never reports an end: the stall timer `scheduled()` lacked). The critic's `lost-last-clip.mjs` now says "played".
- Tests: `tests/js/clips.test.mjs` "a last clip lost after the clip before it has ended ends the line at once",
  "a last clip that never reports its end is called played a little after its end".
- Not seen on a screen: the screens are muted and never clicked, so the Web Audio path does not run there; the
  repro runs the real module.

## Finding 2 (medium): "I cast healing word on myself." spent the turn with no heal

- `game/dm/missed.py _named_target`: with no other figure named, a heal ("roll": "heal") on "myself", "me" or
  "self" targets the hero who spoke, so the repair round is told the exact step. A blow at "myself" is still not
  asked for. Tests: `tests/dm/test_turn_spells.py` (2).

## Finding 3 (medium): a stylesheet that failed made the page say "did not load" and reload

- `web/index.html #load-fault`: only a `<script>` that did not load, or an uncaught error before main.js ran,
  counts; a failed stylesheet, image or sound does not. `window.dmLoad()` (called by main.js) marks the page
  loaded, takes back a fault it had shown and cancels a pending reload.
- Seen (`recordings/join/fix/`): a copy of the play page whose font link pointed at a closed port: no fault, no
  reload, main.js ran (`load-fault-offline-font.png`); a copy whose main.js was missing still said so, reloaded
  once, then only offered Reload (`load-fault-missing-main.png`). Both copies removed.
- Tests: `tests/js/load-fault.test.mjs` (2 more).

## Finding 4 (medium): the guide rule fired on words to a placed person, and on any "guide"

- `game/dm/hiring.py`: the words must ask for someone ("a guide", "any helper", "guide us", "anyone who could lead
  us", "hire"); "the guide rope" and "the guide book" ask for nobody. Words that name someone of the act with a
  capital (the Professor, Folio, Nib, the Mayor) are theirs to answer: no spawn and no join. The kind is the
  spawnable kind the act has most people of (the place plausibly has another), not the first by name; a name list
  only for kobolds, else the DM is asked for a fitting name.
- Decided, against the critic: "Can you help? We need a helper to carry these pies." still asks for the spawn. It
  asks for a helper and names nobody; that is the case the brief meant. Only kobold is spawnable today, so the kind
  choice changes nothing in the slice; it matters for the next act.
- Tests: `tests/dm/test_turn_hiring.py` (12 more, parametrized: 5 that ask for nobody new, 6 that do, the kind).

## Finding 5 (medium): the hire lost whole to a pie handed "from ground g3"

- Cause (`review/voice/server.log` 04:38:55-04:39:08): the reply bundled a pick-up of a far pie, a walk to the
  well and the join; the repair sent a give `"from": "ground g3"`, refused again, and the cut at that give left no
  line (Peep's "Deal!" told of the give's taker), so the whole answer was dropped: "The DM lost the thread".
- `game/dm/turn.py`: when the cut would leave no line of a player's words, the brain is asked once more
  (`LEAVE_OUT`: these acts cannot be done now, leave them out and what tells them as done); its reply is tried and
  cut the same way, and only then is the answer dropped. An engine ask still never repairs. The cost is one more
  call (5-8 s), only where the answer was lost before.
- Tests: `tests/dm/test_turn_hiring.py` "a hire bundled with a give that cannot be done still joins on a last
  call"; `test_turn_unkept.py` now gives the fake brain the third reply (3 calls, then dropped).

## Finding 6 (medium): a downed hero got up at the fight's end with no picture

- `Stagehand.finish_fight`: a `rise` cue for each figure here that comes round at 1 HP, before the quiet
  `fight_over` beat (whose state then changes no figure). Board: `cue-life.js rise`, the figure gets up (its fall
  played back), a green "+1", the arc at the new hp; no light (no spell healed it). `cues.json` has the cue and a
  true reason for `fight_over`; `docs/contracts.md` section 3.
- Seen on the dev page (`web/dev/figures.html`, the new "rise" button): Roman down, mid-rise at 450 ms with "+1",
  standing (`rise-before-close.png`, `rise-450-close.png`, `rise-after-close.png`).
- Tests: `tests/table/test_stagehand_attack.py` (2: the cue, its state equal to the quiet beat's; nobody down, only
  the quiet beat), `tests/js/figures-rise.test.mjs`, the cue lists.

## Low findings

- Seams (finding 7): the claim "the gain grows with the load" is corrected in `docs/notes/voice.md` with its cost
  (a silent wait mid-line when Kokoro is slower than real time; not measured under load). Measured: inside one
  file a sentence pause is about 0.36 s (median of 61), at a seam about 0.1 s; the screen now starts a later clip
  0.25 s after the one before ends (`clips.js SEAM`), so the sentences no longer run together.
- The heal (finding 8): the "+N" (and a hit's "-N") rises beside the head, right of the plates' column
  (`numbers.js numberSide`), so it no longer sits on the plate of the figure standing behind. The sleeve, motes
  and lamp start at the figure's feet (`where()` gives `feet`, a flier's hover): on Folio the light wraps the book
  in the air (`heal-flier-520-close.png`). The day colour is left as it is: the light adds to the scene and must
  not wash out the figure; by day it reads by the number, the lamp on the model and the pale column.
- Process (finding 9): `web/dev/figures.html` is 226 lines again, its fake server moved to
  `web/dev/figures-server.js` (186); section 5's ground names are corrected. No pkill this round.

## Played on two screens (`recordings/join/fix/`)

- `s1`, the scripted slice (live GLM, VOICE=off, screens 9395 and 9396 on the far machine): 11 of 11 promises, "who
  speaks" 25 of 25 on each screen, the checks of every step held, no toast. Then by hand in the same game (the
  Underburrow fight): Nina "I cast healing word on myself." at 6 of 9: the repair round was told the step
  (server.log 05:30:31 "Nina's player cast healing word at Nina"), she healed to 9, the action was spent with the
  heal (`selfheal-guest.png`). Then "I cast healing word on Roman.": both screens frozen 450 ms after the number
  appeared show the light on Roman and the "+1" right of his head, off the plates (`heal-roman-450-host.png`,
  `-guest.png`).
- `b1`, break_it: the slice's first steps and the fight's end held; the steps it never takes are open as before.
  The last call fired once live (05:32:50, the kobold in the bush: two spawns named Nib and Gorp, a pie nobody
  had) and the answer was kept instead of "lost the thread" (3 calls, 25.5 s). "Is there anyone around who could
  guide us" brought Gloob (spawned at the bush step) into the party, and the hire. break_it's own walk to the well
  was refused ("You have not seen that place yet"); by hand Roman walked on, a fight with Nib and Gorp started in
  Well Lane, Nina went down, and at the fight's end she got up on both screens at the same beat with "+1"
  (`rise-live-host.png`, `rise-live-guest.png`: the rise cue live). Then Roman went to the well, Go: Roman, Nina,
  Folio and Gloob stood in the Underburrow (`b1-guide-below-host.png`, `-guest.png`).
- `bot1`, slice_bot (two bot seats, no screens): 11 of 11, checks held; Peep spawned by the repair round (05:44:52),
  joined at "will you join us as our guide" and travelled with the party ("Hired guide with the party in
  underburrow: Peep"). The bundled give came again ("'g1' is not on the BOARD") and the repair kept the join.
- So the guide joined and went down live twice this round (b1 by hand, bot1), as in two of the critic's three.
- Every server and screen I started is stopped.

## For the board builder (join review, low 10; your files, not touched)

1. Underburrow: Folio's model is drawn over Gorp's ring while Folio's own ring at [4, 9] is empty
   (`recordings/join/review/square-ground-host.png`, `rise-dark-close-900-host.png`). The figures side places a
   model at `motion.gx/gz` from its snapshot cell; if the ring and the body disagree only in the Underburrow, look
   at how the zone's cell-to-world offset is applied to rings versus bodies (or a flier's hover tilting it
   toward the camera).
2. The covered-hero view: the well's roof and posts render as a flat black slab from yaw 0, tilt 26
   (`recordings/join/review/s1/17-covered-yaw0-tilt26-guest.png`, `recordings/join/s1/13-covered-yaw0-tilt26-guest.png`).
   Likely the cut-away or x-ray material of the well's set in `diorama/`.
3. A heal on a figure lying in a wall: its blue silhouette pokes out at the start of the rise
   (`recordings/join/review/rise-dark-sequence-host.png`, first frame): the x-ray shows the parts of the lying
   body inside the wall's set. Only worth it if the wall's set can hide a lying figure's silhouette.
