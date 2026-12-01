# Lessons

Read this before you build, check or brief anything here. Part one is what the old project
(archived in `archive/old-project/`, read only) taught us: each failure, and the design rule it led to.
Part two is what this rebuild taught us, numbered so that skills can point at them ("R5"). When something goes wrong
or the owner corrects us, add it to part two (skill `recording-a-lesson`).

# Part one: what the old project taught us

The old game played, but its last live test failed in seven ways (`docs/acceptance.md`): an invented kobold, props
the models did not show, a hit that showed nothing, turns that stuck, a hero who travelled alone, a hero drawn as a
flat picture behind the well, and no clear speaker.
Each one came from a mechanism the old record already described. The rules below make those mechanisms impossible.

## The DM and the board

- **O1. The DM invented people.** The kobold "Scratch" (in a bush, in sunglasses) spoke, was hired as a guide and
  stayed behind at the well, but he was never on the board. Five paths made beings: a background "world keeper" filed
  new people, anyone who spoke was added to "present", the codex filed every new name the DM said. **Rule:** only
  placed figures exist. A new one comes only by `spawn` of a catalogue kind that has a model. Every reply starts from
  a BOARD that lists exactly what is seen and says nothing else exists. A line by anyone not on the board is refused.
- **O2. The words and the models drifted apart.** Nib wore "sunglasses made from two bottle bottoms" and "a pie under
  each arm"; Gorp carried "a stack of pies taller than he is". The models were repainted for rigging (pies moved to a
  back basket, hands emptied) and the text stayed. **Rule:** `looks` is written by looking at the model. What a hand
  holds is a 3D prop on a hand bone. A model change changes its `looks` in the same change.
- **O3. What happened was not shown.** A hit dropped nothing, a caught kobold just faded, a fleeing one vanished: the
  flight was only a line in a persona. **Rule:** hit, drop, catch (a burst of pages) and flee are board events made
  by code, and they are checked on screen.
- **O4. Prompt fixes never converged.** The old review loop logged 98 findings and fixed 70; rounds 7 to 9 still
  found 3 to 8 each, mostly the DM's words against the board. A rule only in the system prompt fired 1 time in 3.
  **Rule:** a rule the DM must keep becomes code: an act's check, a lint rule or a content check.
- **O5. The numbers drifted.** Damage, heals and loot were applied twice (once by the roll, again by the DM's
  restated HP). The DM rewrote stat blocks and said "Two pages home" for one kind of creature. **Rule:** code owns
  every number and every count. Each effect has one source. The DM tells a result after code made it.
- **O6. Word matching moved heroes.** "No charge." made a hero attack the Mayor; "a job at the bakery" walked the
  party to the bakery. **Rule:** moves and attacks come from clicks or from a checked act that names ids. An attack
  act stands only when the player's own words declare a blow.
- **O7. Bare names were filled in wrongly.** Sprocket, a pseudodragon, became a talking clockwork mouse. **Rule:**
  the DM reads a few words of what each figure is and what its model shows.
- **O8. Raw output reached the players.** Glued JSON, JSON inside a spoken line, plan notes read aloud. With deep
  thinking on, the brain spent its whole budget and returned nothing. **Rule:** check the reply's shape, never voice
  raw JSON, thinking off.
- **O9. Events came from nowhere.** The owner: the DM cannot "just hit a player with a lightning" without a reason.
  **Rule:** a world event needs a cause set up in the scene and told.
- **O10. The narration called turns** and got them wrong. **Rule:** the screen shows turns; a line that calls one
  is refused.

## 3D only

- **O11. The flat fallback leaked.** Behind the old well the well went see-through and the hero showed as a flat
  picture. A figure fell back to its picture when its model failed, when its look changed, or with "3D figures: Off".
  **Rule:** a figure is always its own 3D model. A missing asset is an error when the content loads. A covered figure
  is drawn through scenery as its own model, and that is checked at every camera turn.
- **O12. Two boards cost months.** The flat and the 3D board lived side by side until the flat one was deleted.
  **Rule:** one board, 3D. No second path.
- **O13. Highlights looked fake.** A floating glow sprite and a UI ring were "a weird artificial artifact".
  **Rule:** everything a player can use is 3D and lights up from within under the pointer, with its name and a plain
  hint. Never a glow drawn over solid things.
- **O14. Figures stood wrong.** Models were measured in their T-pose (Roman shrank to 73% of his height) and were
  not centred over their base ring ("almost all of them"). **Rule:** measure in the idle pose; centre on the hips.
- **O15. Movement made no sense.** Two heroes stood under the well's roof; heroes walked through oaks and behind
  walls. **Rule:** walls, shut doors and sets block their squares; nobody stands inside a set; an arrival stands
  beside the way back, never on it.
- **O16. A free pack of the wrong style.** KayKit heroes were "cartoonish, they feel like from a different
  universe". **Rule:** a pack is used only when its style fits; heroes and people have adult proportions.
- **O17. The dev page passed what the game failed.** It had no server paths, its walk teleported, its fog was a
  plain circle. **Rule:** the dev page is for looks; behaviour is checked in the real game.

## Multiplayer and turns

- **O18. Turns stuck.** The turn stayed with the player who acted, there was no End turn, "I pass my turn" did
  nothing, and the two screens disagreed. **Rule:** the server holds the fight and puts whose turn it is in every
  snapshot. A turn ends by End turn (always on screen on my turn), by pass words, or when its budget is spent.
- **O19. State lived in the browsers.** Each screen ran its own timeline; an old board update put a hero back on his
  old square; a reconnect replayed lines twice. **Rule:** the server owns all state; snapshots carry a version; a
  reconnect gets the snapshot, not a replay.
- **O20. The party split.** One hero walked into the Underburrow alone and the arrival cutscene played without the
  other. **Rule:** an exit takes the whole party; an arrival cutscene starts when all of them stand there.
- **O21. Two locks deadlocked** (the table waited for the floor, the floor for the table). **Rule:** one lock, and
  nothing slow under it.
- **O22. Nobody knew who spoke.** A quote splitter gave lines to the wrong voice again and again. **Rule:** every
  line has one speaker id from the structured reply; the speaker's figure shows it on every screen.
- **O23. The mic needs a secure page.** Plain http on the Wi-Fi blocks it. **Rule:** two seats on one Mac use
  `localhost:8800` and `guest.localhost:8800` (both secure, both separate players).
- **O24. Features were merged after one-screen checks** and broke with two players. **Rule:** nothing is done
  before a two-seat playthrough of what it touches.

## Voices

- **O25. A test wrote into the real cast book.** Made-up voices and 4-byte WAV files landed there, and Folio's voice
  failed on every engine. **Rule:** tests never write into `art/`, `data/`, `saves/` or `recordings/`; every path
  has an injectable root and tests use `tmp_path`.
- **O26. Long lines waited for their whole voice.** Voicing sentence by sentence cut the first audio of a long recap
  from 10.3 s to 3.4 s, and Kokoro's speed fell under load. **Rule:** voice long lines sentence by sentence; measure
  speed only on an idle Mac.
- **O27. Audio stalled the game.** An "unlock audio" helper paused the narrator and stalled the queue. **Rule:** a
  line whose voice does not start within 20 s plays as text; never touch the playing audio element.
- **O28. The owner chooses by ear.** The narrator (Kokoro `bm_george`, speed 0.86) was picked from an audition; the
  DM's whispers and pause tags were "annoying". **Rule:** voices are auditioned by the owner; a whisper only when
  the story calls for one.

## Process

- **O29. Noise in the owner's Chrome.** A background playtest played music while he worked: "STOP THE DAMN NOISE FROM
  CHROME". **Rule:** never the owner's Chrome; every test page muted; never play sound.
- **O30. The main display shows private things.** The old showcase videos were made with `screencapture`, and only
  Chrome's own display could be recorded (`-D 2`): the main display shows private things (old
  `docs/HANDOFF.md`). **Rule:** never screenshot or record the main display; shots come from a headless screen or
  the browser pane only.
- **O31. "How are you conducting tests if you're not even looking?"** **Rule:** done means you looked at the result
  on screen, close up. Tests and page text are not proof.
- **O32. Self-made stall gates.** Briefs with tight caps and stop points stalled the work: "The blocks were by
  yourself, basically." **Rule:** agents never stop to ask; they decide, write it down and go on.
- **O33. A switch is not consent.** A paid tool's `--yes` flag is not the owner's yes, and a failed call is charged
  too. **Rule:** paid calls need the owner's yes for that run, a plan with the price first, and a line in
  `docs/spend.md`.
- **O34. Hand-made art that never fit.** Hours went into painted stalls; a free kit gave correct 3D stalls in
  minutes. **Rule:** reuse first, a free CC0 pack second, paid last.
- **O35. Unreadable code.** The old `index.html` reached 2,485 lines, "minified, uglified". **Rule:** small readable
  functions, one feature a file, under 300 lines.
- **O36. Work and data lost between trees.** A paid game started from `main` paid again for media that existed only
  on a branch; `git worktree remove` deletes git-ignored files without warning. **Rule:** one working tree; assets
  never live in a worktree.
- **O37. Walls of text.** A long research summary frustrated the owner: it "just gave me a wall of text", and he
  asked for only the key things. **Rule:** answers to the owner are short: the key choices and the costs, in a few
  bullets or a small table; detail only when he asks.
- **O38. Lessons kept the old project alive** where they were written down in the same change as the fix: its
  `CLAUDE.md` made every build, audit or playtest add its lesson to the campaign guide (`docs/CAMPAIGN-DESIGN.md`
  section 13) and change the guide's rule with it. **Rule:** every lesson goes into part two of this file in the
  same change as its fix, with one rule, and the skill it touches changes too (skill `recording-a-lesson`).

# Part two: what this rebuild taught us

1. **Headless Chromes ate the Mac.** Each screen took about 1.4 GB and drew frames all the time; finished agents left
   theirs running. **Rule:** at most the cap in `tools/eye-place.mjs` (2 on this Mac; the remote's `most`), one
   screen per agent, stopped with `node tools/eye.mjs stop <port>` when done. The idle watchdog closes a forgotten one
   after 180 s. When `recordings/eye-remote.json` exists the screens run on that machine.
2. **zsh does not split `"$VAR"` in a `for` loop**, so a loop meant to kill a list of PIDs ran once and did nothing.
   **Rule:** pipe the PIDs to `xargs kill`, then check with `ps` that the processes are gone.
3. **`pkill -f pattern` inside `ssh` killed its own shell**: the remote shell's command line held the pattern too.
   **Rule:** write the pattern with the bracket trick: `pkill -f '[a]i-dm-runner'` (only the lead cleans up; agents
   never `pkill`).
4. **A page left open while builders edited the tree** loaded half-changed code and data ("the kit model undefined
   did not load"). **Rule:** reload before you judge; never judge a look from a page opened before an edit; tell the
   owner when a stable build is up for him to watch.
5. **`git checkout <file>` threw away two rounds of work.** An agent backed out a trial and also reverted the
   uncommitted edits of earlier rounds in that zone file. **Rule:** the lead commits a checkpoint after every green
   round. Agents never run `checkout`, `restore` or `stash` on the shared tree; to back out, copy the file aside first.
   Format and lint only your own files: another agent may be writing the folder next to yours.
6. **A load failure said nothing.** A script file that failed to load left the page on "loading..." for ever, and a
   board that stopped drawing went black in a playthrough with the cause only in the console. **Rule:** a page shows
   a load failure in words (`#fault`, the board watchdog); a playthrough reads the console (`eye.mjs logs`).
7. **The content check said "sound" while the board could not load a set.** **Rule:** the content check is the one
   gate and covers everything the board loads: models, set shapes, paintings, grounds. A new kind of content comes
   with its check in the same change.
8. **The DM kept inventing people and props until the lint knew the board.** **Rules:** the lint's words come from
   the content (`looks`, a zone's `about` and `places`, the sets); the repair round shows the brain its own refused
   reply; a reply is cut at the first act that is still refused instead of dropped whole; broken JSON is mended
   (`game/dm/json_mend.py`).
9. **A plain JSON object is faster than a tool call**: about 4.5 s against 7.3 s a reply on GLM, with thinking off.
   When the prompt asked for JSON while the call forced a tool, it took 16.6 s and 1 reply in 6 was valid. **Rule:**
   plain JSON, shape checked by `game/dm/reply.py`; the prompt asks for the shape the call expects. `docs/SPEC.md`
   sections 2 and 6 and the `docs/contracts.md` section 5 heading still say "forced tool call": they are out of
   date, `game/dm/brain.py` is right, and the lead updates SPEC (a writer of lessons or skills does not).
10. **Fights must be played many times by bots before the numbers are trusted.** The kobolds downed both heroes in 3
    of 8 runs until their to-hit and damage came down (then +2, 1d3; see 28 for today's numbers). **Rule:** a new
    fight or creature is played by the bots several times, and its numbers are changed only with that count in hand.
11. **Kokoro's speed follows the Mac's load**: about 4x real time idle, 0.4 to 0.5x while builders run. **Rule:** keep
    clips of fixed lines (`game/voice/kept.py`), voice long lines sentence by sentence, never judge voice speed while
    builders run.
12. **Do not repair a model's mesh by hand.** Generating a new model was quick and cheap (the pie cost $0.30).
    Cutting a baked prop out with a `hide` capsule is fine; reshaping geometry is not. **Rule:** a wrong model is
    replaced. A paid generation only with the owner's yes for that run, a plan with the price first, inside the caps
    in `docs/spend.md`, and its line in `docs/spend.md` before the call (O33).
13. **The ground paintings were made for thick walls.** When the wall rule changed they showed stone aprons round the
    buildings. **Rule:** when a geometry rule changes, repaint the ground by script (`art/kit/grounds/*.py`), keep
    the original, and give each new painting a new file name (a remote browser keeps the old one).
14. **Builders said "done"; an independent critic then found 21 visible problems.** **Rule:** every look task gets
    an independent critic who judges screenshots at close range, from several sides and distances, and is told to
    be critical.
15. **Remote screens failed on two of three machines.** When the Mac could take no more screens, Chrome on the rtx
    machine hung on every http page load and the office machine's uplink from home was about 0.2 MB/s; the third
    machine (the test machine) works with the flags in `recordings/eye-remote.json`. **Rule:** remote screens run only on the test machine,
    through `recordings/eye-remote.json` as it is; keep the load there modest (it also hosts the owner's live game);
    when the work ends the lead removes `~/ai-dm-runner` there and deletes that file.
16. **Workflow agents inherit the session's model unless pinned.** **Rule:** pin the model and the effort on every
    build agent.
17. **A headless screenshot does not draw the mouse pointer.** **Rule:** check a cursor by reading the cursor style
    the page set (`canvas.style.cursor`).
18. **An unnamed third player turned up in the runs.** It was taken for a fault, but it was the owner watching from
    his own page with no seat (`docs/notes/fixes.md` F); the game now shows him as "someone (watching)". **Rule:**
    the two seats are `http://localhost:8800` and `http://guest.localhost:8800`; a watcher, the owner included, uses
    `http://watch.localhost:8800/?mute=1` and takes no seat; a third client with no seat is a watcher, not a fault.
19. **A playtest finding can be wrong.** Play-1 listed Gorp's ladle and Nib's clipboard as inventions (both are in
    their `looks`), and "the toll kobolds never walked back" (the report read the last snapshot, where the fog of
    war had hidden them). **Rule:** check a finding against the content and the beats before fixing it; a check
    reads the cues, not only the last snapshot.
20. **State that belongs to a zone leaked into the next one.** A group that noticed the party in Thimblewick never
    noticed it again in the Underburrow; Gorp used his Thimblewick flee rule there; the DM read Thimblewick's last
    lines as if said here. **Rule:** zone state and zone rules are scoped to their zone and reset on arrival; the
    prompt says where each line was said.
21. **A new system dropped an old rule.** The fog of war replaced the "hidden indoors" rule, and the Professor's
    ghost came back on the tower roof. **Rule:** when a new system takes over a job, the old rule's tests stay.
22. **A heal changed a figure with no picture.** The owner: "I noticed that healing effects have no graphical
    visualization." The stagehand sent a heal as a plain state beat (`game/table/stage_attack.py`), so the bar
    moved and nothing showed on the board; the same was true of going down, getting up at a fight's end, and
    joining or leaving the party. **Rule:** whatever changes a figure is a cue with a picture. The one list is
    `web/js/board/figures/cues.json`; `tests/table/test_cue_names.py` and `tests/js/figures-cue-names.test.mjs`
    fail when a rules event has no cue or a cue has no handler, and the stagehand refuses an unlisted beat.
23. **The fog looked right on the dev page and wrong in play.** The dev page draws a round fog (`fog=x,y,r`); the
    server's fog follows sight lines, so only the near squares of the well were seen and its roof and far wall
    stood black from a low camera (`recordings/join/review/s1/17-covered-yaw0-tilt26-guest.png`). Three players
    wrote it down as a low finding before anyone looked for the cause. **Rule:** judge fog, sight and hover on
    the real play screen with a real game, not only on the dev page; a tall set seen at one square is seen whole
    (`game/rules/sight.py` `whole_things`, `tests/rules/test_sight.py`).
24. **New game did nothing on an open screen.** The page had no button for it, so nobody had pressed it: the
    scripted run sent `new` over HTTP and then loaded fresh pages. A screen keeps the state with the highest `v`
    (`web/js/play/states.js`), the new game began again at 0, and every open screen dropped it
    (`recordings/mine/final2-lost-run/n2-after-new-game.png`). **Rule:** a command is done when it has been pressed on a
    real screen with a second screen open, not when its route answers 200; a new game's `v` goes on from the old
    one (`tests/table/test_commands.py`).
25. **A hero stood with her head inside a set.** The square under the well shaft in the Underburrow (C10) was open
    floor, the shaft's stone collar hangs there at head height, and Nina arrived on it: her head was drawn as a
    covered silhouette (`recordings/mine/final/z1-nina-close.png`). **Rule:** a square under a set part that hangs
    lower than a head is rock or blocked in the zone's map; after placing a set, look at a figure standing on
    every free square beside it.
26. **A beaten party got up only to go down again.** Heroes who lost a fight came round at 1 HP; in the Underburrow
    the two thieves attacked right after the arrival and their first blow put Nina down again
    (`recordings/mine/final2-lost-run/report.md`). The owner, asked whether a beaten party should get half its
    health back: "Yes, half health". **Rule:** a beaten party comes round at half its health, rounded up
    (`game/rules/fight.py` `finish`, `tests/rules/test_fight.py`); a playtest plays the lost fight too and goes on
    into the next one, because a rule for losing shows its fault only in the fight after.
27. **The second hero stood up before her own cue.** At a lost fight's end both heroes got their health in one go
    and then two `rise` cues were sent, each with the same state; the page synced the first cue's state and stood
    Nina up by that plain sync, a moment before her own cue and her "+5" (review of the half-health change,
    `web/js/board/figures/cues.js` `takeState`). **Rule:** when one action changes several figures, each change is
    made and its cue recorded in turn, so a cue's state shows only what that cue changed (`game/rules/fight.py`
    `finish` tells each one as it comes round; `tests/table/test_party_beaten.py`).
28. **One lost run in two looked like a hard fight; the count said 96 in 100.** After a bot lost the pie fight in one
    of two full runs we feared the first fight was too hard. A dice-only count of 20000 fights said Roman and Nina
    won 96 to 98 in 100; the weak lines were the rematch after a loss (84 in 100) and the two-wizard pairs. The
    owner: "You should weaken the enemies more and more until the odds are sufficiently correct. Do not edit the
    odds themselves." The thieves went from AC 12, claws +2 to AC 7, claws -3 (their AC moved the odds most: pack
    tactics blunts a lower to-hit). **Rule:** count before and after you tune: `.venv/bin/python -m tools.odds
    --opening all` (the rematch too; `--all-pairs` for the other heroes). Change only the foes' own numbers in the
    act, never the dice or the rules; `tests/tools/test_odds.py` fails when the fight gets hard again.
29. **An ask gave the DM words the lint refuses, and only on one of the ways a rematch starts.** The rematch ask
    says the heroes act first; said back as "Nina acts first" it is refused by `lint_turns`. The review also found
    the DM was told "ready for them this time" when the foes noticed the party but not when a hero's blow opened
    the rematch. **Rule:** an ask that gives the DM a fact about turn order also says never to name whose turn it
    is, and a fact for the DM is given on every way the thing can start (`game/table/telling.py` `_rematch` and
    `READY`; `tests/table/test_rematch_blow_told.py`).
30. **A test timed itself and failed on a busy Mac.** The odds guard asserted "under 3 s"; with other agents' tests
    running it took 3.95 s and failed with the right counts. **Rule:** no wall-clock assert in a test; seeded counts
    only. Speed goes into the notes.
31. **A screenshot at another size showed name plates in the wrong place.** `tools/eye.mjs shot <file> <port> W H`
    set the page size and took the picture in the same instant, so the 3D canvas was already stretched while the
    HTML over it (plates, tips, numbers) still stood where the last frame put it; and the page went back to the
    window's own size when the call ended, so play happened at 1600x857 and only the picture at W x H. Part of the
    playtest's "plate far from its figure" was this (`recordings/after-slice/plates/`). **Rule:** `shot` now waits
    for the page to lay out and draw at the new size before the picture; before fixing a look seen in a shot,
    measure it in the live page (`dm.figureAt`, the element's box) and compare.
32. **A figure whose feet were off the screen lost its plate, and the others then laid theirs on it.** One point (the
    base front) decided "on screen"; the front figure of a column seen low dropped out of the layout. **Rule:** a
    figure is on screen when any of its points is, and everything on screen stays in a layout even when its own
    part is not drawn (`web/js/board/figures/labels.js` `plateShown`).
33. **A layout cost that jumps at a threshold made plates flip every frame.** "Hidden or not", "crosses a body or
    not" changed as a head bobbed a few pixels; a fixed bonus for staying made a bad place stick. A made-up test
    passed on the faulty code. **Rule:** grade such costs by depth or length, discount only the plate's own cost for
    staying, and test calm on measured page data during a camera glide (`tests/js/figures-plate-critic.test.mjs`).
34. **New door parts gave away a secret door, and a light tuned on the dev page was too faint in play.** The stub and
    the cut-open wall drawn for a door on a sunk wall were drawn for a hidden door too (critic's probe); the hover
    light at the dev page's strength hardly showed on the darker play screen, and the door's own parts take no room
    lamps (the wall square counts as outdoors). **Rule:** whatever is drawn for a door asks "is it hidden?" first,
    with a test that has a hidden door (`tests/js/board-door-hover.test.mjs`); a light's strength is judged on the
    real play screen with the pointer off and on (R23).
35. **A capped value fed to a shader made a designed effect impossible while its unit test passed.** The rim
    distance was capped at 3 squares, so the rock's fall into the dark from 1.5 to 7 squares never happened; the
    test checked only the pure tone function. **Rule:** test the range the shader really receives: build the
    geometry in node and check the attribute (`tests/js/board-rock-relief.test.mjs`).
36. **A check that kept the fight object by identity never ran in the real game.** Every snapshot is a new object,
    so "the same turn" compared with `===` was always false; the unit test reused one object and passed. The
    covered-fighter check on both real screens found it. **Rule:** compare a turn by round, place and current
    fighter (`turnBegins` in `web/js/ui/fight-camera.js`), give tests a fresh snapshot for the same turn, and for
    anything laid over the board measure the page parts as the page shows them at each turn start, on both screens
    and at 1024x768 too.
37. **The DM told a blow and "Nina is down" before the dice, and the dice then missed.** When foes noticed the party
    the DM was asked to tell it in a call of its own, with the words "They strike at once ... before the blows"; it
    answered with a hit and a hero down, and only then the creature's turn rolled a miss. Nina stood all the time
    (`recordings/mine/after1/beats.jsonl` 131 to 146). No lint rule knew a standing figure told as down.
    **Rule:** the DM is never asked to tell what dice have not made: a notice with a creature up is told in the
    same call as that creature's real turn (`game/table/jobs.py` `_noticed`, `game/table/creatures.py` `run`), and
    in a fight a standing figure told as down is refused (`game/dm/lint_shown.py`). When you read a run's beats,
    read each line of the DM against the roll that follows it, not only the rolls.
38. **The roll card showed the word "null" after every miss, since the first day.** `root.append(a, b, cond ? node :
    null)`: a browser writes a null handed to `append()` as text. Unit tests of the card's text passed; nobody read
    the card on a shot. **Rule:** never hand `null` to `append()`; a page part that shows a result gets a test
    through the test DOM for the empty case (`tests/js/roll-card.test.mjs`), and on a shot read every word on a
    card, not only its verdict.
39. **The owner's saved lobby still held the thieves' old numbers after they were made easier.** A game is saved with
    every person's stats in it, and the lobby in `saves/current.json` was made that morning; `make play` would have
    gone on from it at AC 12, claws +2. Found only because a test run reused a run folder with an old save in it and
    its rolls read "+2" and "AC 12" (`recordings/mine/final2b.log`). **Rule:** a saved lobby is made anew from
    today's content at server start (`game/table/setup.py` `refresh_lobby`, `tests/table/test_table_lobby_refresh.py`);
    a game in play keeps its numbers, so after a content change say so and tell the owner to press New game. A
    playthrough run always gets a new run name: `server.sh` goes on from the save it finds in the run's folder.
40. **After New game, End turn did nothing for the same hero in the same round.** The turn bar remembered "this
    hero pressed End turn in round N" and never forgot it, so in a new game the same hero in the same round could
    not end the turn. Nobody had pressed New game in the middle of a fight and fought on; the critic of the
    difficulty setting did. **Rule:** what a page part remembers between renders is cleared when the thing it
    stands for changes (another fighter's turn, the fight's end, a new game: `web/js/ui/turnbar.js` `holdTurn`,
    `tests/js/turnbar.test.mjs`); a playtest presses New game in mid-fight and plays the next fight too.
41. **A setting changed while the DM was answering missed that answer's roll.** A job works on its own copy of the
    game; the host's new difficulty went to the table's game, the running answer rolled at the old level and its
    beats showed the old level again. **Rule:** a setting of the table that a roll or a snapshot reads is taken
    from the table at each snapshot and just before each roll (`game/table/director.py` `Work`,
    `game/table/stage_attack.py`), with a test that changes it while a job is held open
    (`tests/table/test_difficulty_command.py`).
42. **A workflow's checking stage made the owner's Mac unusable.** One verifier was started for every review
    finding, all at once: about eighteen agents, beside a critic with two headless Chromes (software rendering) and
    a game server on the Mac. The load average passed 200 and the swap was full. The owner: "Absolutely killing my
    machine. I'm unable to use it." **Rule:** on this Mac never more than two agents at a time, in every phase: a
    list of findings or files is run in batches of two, never with a bare `parallel()` or `pipeline()`; headless
    screens run on the test machine (`recordings/eye-remote.json`), not on the Mac; agents start test runs with `nice -n 19`
    and node tests with `--test-concurrency=2`. When he says the machine is slow: stop the workflow first, then the
    screens and servers by PID, then explain.
43. **A test run wrote into the owner's own settings.** A playthrough server had its own saves but shared `data/`,
    so the first run with the new settings would have written `data/settings.json` (the owner's brain and keys) and
    could have played on a paid brain he had chosen. The critic stopped before it happened. **Rule:** a playthrough
    run has its own root for everything it writes (`tools/playthrough/server.sh`: `DM_ROOT` is the run's folder) and
    always the free brain (`DM_BRAIN=glm`); when a feature adds a new file the game writes, check where a test run
    puts it before the first run.
44. **A new secret met an old, easy trust rule.** Any screen that sent the client id "host" was taken as the host;
    that was harmless while the host could only start a game, and a real hole once the host could read and set API
    keys. A review of the settings found it (`game/table/identity.py`). **Rule:** when a feature adds something worth
    stealing or spending (a key, a paid call), review again who the game takes for the host and every route that
    trusts it, in the same change.
45. **The owner's dictation caught the game's own narrator.** His list of wishes ended with "And the windmills are
    striped like sweet", which is the prologue's line, spoken by the game while he dictated. I was one step from
    repainting the windmill. **Rule:** a wish that sounds like a line of the game is checked against the content
    (`grep` the act and the world) before it is planned.
46. **I designed a title screen without the old one's name, picture and music, though the report on the old game
    listed them.** The owner on seeing it: "The name of the game should be like it was for the other game ... the AI
    of Sauron" and "The backdrop had a nice effect, and ... we had a very cool background music and image
    previously." **Rule:** for a screen the old game had, the design starts from the old screen (its words, picture,
    motion and sound, in `archive/old-project/code/web/`), and names what it leaves out and why.

47. **A stopped agent left a loop running, and the owner saw that I had not stopped.** On 2026-11-16 the owner asked
    for a pause before sleep. I stopped the workflow, the game server and the screens and said "full stop"; he
    answered "It appears to me you did not stop." A page agent had started a keep-alive loop (it touched the screens'
    `.last-command` every minute and waited for a stop file) and the SSH connection to the test machine was still open:
    stopping an agent does not stop what it started in the background. **Rule:** a brief forbids keep-alive loops
    and loops that wait for a stop file (a screen that closed is started again). Before saying "stopped", the lead
    lists what is left and closes it by PID: `ps -eo pid,etime,command | grep -E 'python.*game|node .*eye|sh -c
    while|ssh'`, `lsof -nP -iTCP:8800 -iTCP:8810 -iTCP:9395 -iTCP:9396 -iTCP:9397 -sTCP:LISTEN`, and
    `ssh -S /tmp/eye-<host>.sock -O exit <host>`.
48. **The remote test screen showed an old model after the file was replaced.** In the weapons job (2026-11-16) a
    builder replaced a GLB under the same name and stopped and started its screen, as lesson 13 says; the screen
    still drew the old model, because the remote browser keeps `/art/` files for an hour
    (`docs/notes/weapons.md`). **Rule:** a changed model or painting gets a new file name (`mace-cleric-2.glb`) and
    the skin points at it; the replaced file moves to `art/kit/raw/`. Starting the screen again is not enough.
49. **An approval given while agents ran did not reach them.** The owner raised the weapons cap ("Yes, $1.50
    more") while a workflow was running. I wrote his words into `docs/spend.md`; the fix agent found the note and
    rightly made no paid call on it ("A file note is not the owner's yes to me"), so the retries waited for a new
    round. **Rule:** an approval or a raised cap reaches an agent only in its brief, with the owner's words; when
    one arrives mid-run, the lead plans a new round for it and tells the owner so, and does not expect a running
    agent to pick it up from a file.


50. **The slice's script clicked buttons the new panel no longer had, and the run still looked good.** On
    2026-11-17 the action panel replaced the turn bar's `.atk` buttons with `.tile`s; the playthrough script
    (`tools/playthrough/slice.py` `attack_with`) still looked for `.atk`, returned a string instead of failing, and
    run `recordings/wiring/panel-1` passed every step check while the heroes made no attack in the whole fight (no
    hero roll in `beats.jsonl`); only the promises "a hit on Nib drops a pie" and "a catch bursts a kobold" were
    unticked. **Rule:** a page change that renames or replaces a control greps `tools/` for its old selector in the
    same change, and a script's click on a missing control throws, so the step records an error (slice.py does now).

51. **The DM never saw a person's `knows` or `secrets`, and nobody noticed for a whole campaign.** In the final play
    of The Invitation (2026-11-19, `docs/notes/final-playthrough.md`) the DM had Father Emeric say Henrik stood at
    the church last winter, had Lady Sabine deny feeding on Ilona, had Tobias say he never asked to whom the ledger's
    names went, and gave the dumb dead full sentences. `game/dm/prompt.py` sends only each person's persona, cut to
    its role and the first clause of its trait (about 60 characters for this act, whose prompt is over the limit),
    plus the house rules, the ways of the creatures in sight, the quests and the cutscene beats; no code outside the
    content checks reads `Person.knows` or `Person.secrets`. Two hundred lines of facts were written for nobody.
    **Rule:** a fact the DM must keep goes where the prompt carries it: the house rules (whole), a creature's ways,
    a quest summary, a cutscene beat, or the first clause of the persona's trait (what a figure cannot do first:
    "he cannot speak, ..."). Read the prompt the act really gets before a play:
    `uv run python -c "from pathlib import Path; from game.content.load import load; from game.dm.prompt import
system_prompt; print(system_prompt(load(Path('content'), '<world>', '<act>')))"`.

52. **A cutscene staged a figure on a door square, and the lord walked through the inn to reach it.** "The lord at
    the door" put Lord Aurel Varga on the inn's yard door (M15); the shortest path from his gate ran in at the front
    door and across the room, and when a hero stood on M15 he stopped inside the inn (`recordings/final-play/play1`,
    beat 269, shot `09-lord-inside-the-inn-guest.png`). Earlier plays had the same path in their beats; nobody read
    it. **Rule:** a figure that must stay outside is staged on an open square outside the building whose straight
    path from where it stands does not cross a door, with an `after` walk back to its post, and the play reads the
    `walk` cue's `path` of every staged figure.

53. **A mishap was told as more than it did.** In the first play of the DM's patience (2026-11-19,
    `recordings/patience/inv1`, beat 118) the cooling mishap (the people think less of the party, no HP) was told
    as "Molten wax runs over your hand and scalds it raw", because the DM was asked to tell every mishap as "a
    ridiculous accident". The story said a burn; the board showed a hero at full health. **Rule:** what the DM is
    asked to tell matches what code changed, kind by kind (`game/dm/prompt_patience.py` `TELLS`: a cooling in the
    people's faces, no injury; a jinx as bad luck, no injury; only a hurt as an accident that hurts), with a test
    (`tests/dm/test_prompt_patience.py`); read each mishap's telling against its beat in the play.

54. **The light of a way out was blocky, then came from a line on the ground.** On 2026-11-23 the first road light
    (`recordings/edge-demo/exit4-hover-close.png`) was bright enough for the post pass's glow, which is read from
    small mipmaps, so it came out in blocks; the owner: "the glow-up of the passage is weirdly pixelated and ugly".
    The next one stood on the map's edge and "is seemingly a literal line in the ground that glows upwards ... i
    want the light to come from the actual passage beyond it ... from a plane, not a line". A critic then found the
    sun's shadows stopping in a straight line at the edge (the shadow catcher lies on the map only), and an upright
    light cutting a leaning tree card in a straight line. **Rule:** an added light stays below the preset's
    `post.glowFrom`; a light that marks a way comes from a source past it (`web/js/board/diorama/road-glow.js`: a
    door of light up the road), and fades softly where it meets the ground; anything drawn on the map only (the
    shadow catcher, the grid) fades out before the edge; a flat light among the cards turns and leans as they do
    (`cutouts.js` `LEAN`). Look at every edge from the camera's side as well as across the board.
