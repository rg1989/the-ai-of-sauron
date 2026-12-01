# The table and the running server: notes

Part 2 of the integration (docs/integration.md sections 1, 3, 4, 6, 7, 9). Files: `game/table/{table,commands,
director,jobs,creatures,cutscenes,triggers,setup,publish,telling}.py`, `game/__main__.py`,
`game/content/__main__.py`, one line in `game/config.py` (`DM_SAVES`). Tests: `tests/table/{tables.py,
test_table,test_table_setup,test_table_triggers,test_table_cli,test_commands,test_director,test_cutscenes}.py`,
`tests/slice/{test_slice,test_slice_http}.py` (81 tests). Tools: `tools/playthrough/{bot,slice_bot,checks,report}.py`.
Whole suite: 974 passed. Ruff clean; every file under 300 lines. After the review fixes (below): 1016 passed.

**Files beyond the brief** (one feature a file): `jobs.py` (the director's jobs), `creatures.py` (creature turns,
the end of a fight), `publish.py` (events -> numbered, voiced beats), `telling.py` (facts for the DM and plain
lines), `tools/playthrough/checks.py` (section 8 checks, one-line beats), `report.py` (report.md).

## Interfaces

```python
Table(content, brain, speaker, saves, clock=time.monotonic, rng=None, game_ids=new_game_id, hear=None, ticker=True)
  # the http.Table protocol: hello(player) state(player) subscribe unsubscribe command(player, kind, args)
  #   audio(rel, timeout) transcribe(player, seat, audio, ext)
  .lock (RLock) .game .floor .beats .clients .speaker .brain .end_pending .generation .director
  .view(game) -> snapshot (+ map.name; lobby: "ready")   .publish(events, game=None) -> beats (lock, save)
  .publish_state() -> beat   .run(job, reason, *args)   .tick()   .idle(timeout)   .stop()
commands.run(table, player, kind, args) -> {"v", ...}; commands.move_due(game, content)
Director(table): add(job, *args) busy() wait_idle(timeout) stop();  Work: stage game publish() busy(reason, why)
  answer(hero, said, instruction) tell(instruction, plain) take_end_pending()
jobs.JOBS: open_game, player_says(hero, text), after_attack(hero, result), after_move(hero), after_turn, arrive;
  jobs.settle(work, hero, outcome=None)
creatures.run(work); creatures.finish_if_over(work, told="", plain=()); cutscenes.play(work, scene)
triggers.TRIGGERS {start, enter, meet, pages} -> Trigger(moments, fires); triggers.due(game, content, moment)
setup.new_game(content, game_id); setup.begin(game, content); setup.lobby_heroes(game, content, names)
game.__main__.build(config) -> (table, server) | None; main(env=None)
python -m game.content [--content DIR] [--art DIR] check | new item|person|zone <id>
tools.playthrough.bot.Bot(port, guest=False, client="guest-1", on_beat=None): start stop name claim begin new say
  walk attack travel end_turn wait_floor_open(timeout, after_v) seat() get_state() beats beats_since(seq)
```

## Decisions and why

- **A job publishes a deep copy; its stage keeps its own objects.** Locals a job holds stay valid across batches.
- **v never goes back.** A job's copy was taken at an older v; `publish` lifts it to the table's v first. Found by
  the first (dry) bot run (the guest saw an older v with another current fighter); the slice test now checks it.
- **Every beat with a state gets a new v**, state beats too (floor or presence changed). **A line carries the
  state it is spoken in** (the last snapshot before it), so the screens and the checks see who stands there.
- **The floor closes before a command's batch is published** when a job follows, so no snapshot of that batch
  shows it open (bots and screens read the newest snapshot).
- **Owner names for "Waiting for X's screen"**: the client's name, else the seat's owner_name, else the hero's.
- **Host**: the first player to open a stream; this Mac ("host") takes it over whenever it connects.
- **End turn** (after the review): `table.end_pending` is the turn it was pressed on, `(hero, round)`
  (`director.turn_of`), set only while a job queued on that same turn runs; consumed by `settle` or `_finish` only
  on that turn, dropped when a job ends and its turn is over. While any other job runs (creature turns that handed
  the turn back, a cutscene) End turn is refused with the floor's sentence. The director counts jobs (each with
  its turn) under the table lock and drops a job inside `_finish`'s lock, so End turn never sees a finished job.
- **Pass words** (in a fight) show the player's line, end the turn, then `after_turn`: no DM call for the pass.
- **Creature turns** go through the stagehand (`walk`, `attack`, `flee`) from `tactics.plan`, one batch per turn,
  then ONE `tell` for the run. When the run (or a hero's blow) ends the fight, the creature narration (or the blow)
  and the aftermath are ONE brain call ("fight_over" beat first). Brain failure: plain lines ("Gorp misses Nina.").
- **Engine asks** (`Work.tell`, hero None): only an act marked `engine` (emote) runs; any other act is refused
  (`acts.ENGINE_ASK`) and repaired once; still there, the tell fails and code writes the plain lines. The asks say
  "send say steps only" (`telling.NO_ACTIONS`, the cutscene beat too). Engine asks run `dm.turn.answer` on a fork; a failed brain leaves the stage untouched and code
  writes the plain lines. A player's own message (`Work.answer`) shows the toast on failure.
- `noticed`: a group that does not talk starts a fight (`start_fight` with no opener); one that talks is recorded
  and speaks first. `meet` cutscenes: a hero within 4 squares. Zones opening by pages open in `settle`.
- **Cutscene walks** use a budget of 120 squares (the toll kobolds cross the mine); a walk that cannot be made is
  logged and skipped. The DM's beat ask quotes the lines with the sound tags dropped.
- State events with `what` for changes with no cue: `action_used`, `noticed`, `zone_open` (beside the stagehand's).
- `transcribe` checks the seat under the lock and runs speech to text without it; any failure is a 409 sentence.
- `DM_SAVES` (config.py): moves only the saves, so a playthrough keeps its own folder. `python -m game` warms
  Parakeet only when VOICE=kokoro. The content CLI writes the new entry, runs the check and prints the problems
  that name it as "Fill in:" (a person needs a model and a voice; an item and a zone pass as written).
- Bot: polls `/api/state` until the floor is open at the reply's v or later; posts `heard` for every beat.

## The live runs (GLM glm-5.3-flash, VOICE=off, port 8805, saves under recordings/playthrough/)

Eight runs, every one from the first line to the Underburrow cutscene and a DM answer there. The section 8
checks (same v and current on both screens, every speaker on the board, no fight outside a fight) held in all
eight (the v bug above was found by a dry run with no brain key). Five runs show all 11 slice promises; in three both heroes went down
to the kobolds (the fight ends, they come round at 1 HP, the party still goes down the well).

Final runs (`recordings/playthrough/final2-195232/`, reports `20261114-195500` and `20261114-195645`): all 11
slice promises checked. Run 2 transcript: prologue, opening, the Great Sneeze (three fixed lines, four DM lines
by the Professor, Folio and the narrator, ending on a choice); Roman out of the tower (I15 opens), Nina to Well
Lane; Nib notices first; Nib misses Nina; the guest's "I grab a pie!" on Roman's turn is 409 "It is Roman's turn.";
Roman's shout became an attack by the DM: a hit for 6, two pie drops, Nib bursts (pages ["kobold"]); Gorp flees
down the well; one call tells the flight and the aftermath; Folio has no guide to offer (the DM tried to bring
Nubbin from the Underburrow: 8 steps refused and dropped); the party (Roman, Nina, Folio) goes down; the toll
kobolds walk to the ladder, speak, the DM plays the beat, they walk back to V20/V22/T23; Nina asks the toll.

Timings, both final runs: 32 brain calls, 3.1 s min, **5.4 s median**, 9.0 s max a call (in about 5,500 tokens,
out 50-360). A DM answer (with its repair round) 2.5-14.4 s; a bot step that waits for the DM: median 6.7 s and
9.5 s, max 22.2 s (a talk with a check hop and two repairs).

## Wrong in other packages (seen live; not fixed here)

- DM prompt (dm core): engine asks say "Add no actions", yet replies add acts (a second `fight`, hero acts on a
  creature's turn, emotes, a `walk` of a figure from another zone): each costs a repair call (about +5 s). A
  "narrate only" mode in `turn.answer` (acts dropped without a repair) would halve those. The DM turned "Oi! Drop
  those pies!" into an `attack`, and once sent `end_turn` after a talk. Narration says whose turn it is ("Roman,
  the pie thieves are yours to handle").
- Lint (dm core): passed "Folio flutters onto the well's red roof" (a move with no walk), "teacup crown bobbing",
  "Fizzwick taps her abacus", "crumbs all down their waistcoats", "the kobolds weigh Roman's staff".
- Rules/content balance: kobolds (+4, 1d4+2, pack tactics) won initiative and downed both level-1 heroes (8 and 9
  HP) in two rounds in 3 of 8 runs.
- Play screen: a `toast` beat (the DM lost the thread, the game tripped) is ignored by `play/player.js`.

## Review fixes (two reviewers, 25 findings; tests first, in tests/table/test_{director_turns,table_saves,
creature_flee}.py, tests/dm/test_{acts_rules,turn_unkept}.py)

- **Trips and stuck jobs**: `director.recover(table, text)`: the toast, the creature turns end until a hero's turn
  (or the fight ends), the floor opens. A trip uses it; so does `give_up` when `Table.tick` sees a job past
  `JOB_LIMIT` (300 s): the generation goes up (the stuck job publishes nothing), a new Director takes the queue.
  A creature's turn is skipped, not retried: a bug in tactics would trip on every retry.
- **Saves**: every state beat is saved (lobby seats, host, v and seq survive a restart). A save the disk refuses is
  logged and the game goes on (`Table._keep`); `_commit` opens the floor if a publish raises. A bad save is kept
  as `current.bad-<time>.json` (`game/table/saved.py`). At load the cutscene the save was in, or a due `start` /
  `enter` scene never played, plays again from its start (job `play_scene`): its fixed lines are heard twice.
- **During a job**: `seats.carry_owners` keeps the table's host and owner names in every published copy (a name or
  a host takeover during a job used to be undone). `name` stays allowed in play (the screens send it on load).
  The floor stops waiting for a screen that is no longer online (`floor.tick(now, online)`). A job's stagehand
  reads the snapshot under the table lock (`Work._view`).
- **Setup**: more seats than hero spawns: the extra heroes stand on the free square nearest the last spawn; a start
  zone with no spawn raises. `rules.travel`: a zone with no way in is refused, not (0, 0).
- **Flee**: one route: `rules.tactics.flee_route` and `run_flee` (public now); `stage_moves.flee(stage, who, path)`
  plays the path the tactics planned.

Live (GLM glm-5.3-flash, VOICE=off, port 8805): three runs after the fixes, each to the Underburrow and a DM answer
there, section 8 checks held in all. Run 1 and 2: 2 of 11 and 3 of 9 tells fell back to plain lines (GLM kept a
`fight`, `flee`, `end_turn` or `walk` in an engine ask after its repair); after the stronger "say steps only" text,
run 3 (`recordings/playthrough/review3-203334/20261114-203531/report.md`): all 11 slice promises, 0 of 8 tells
failed, 11 answers, 14 calls, median step 6.3 s, max 12.8 s.

## Not done

- Not looked at on screen: no headless Chrome screens, no screenshots (`server.sh`, `play.py`, `break_it.py` of
  integration section 8 are not built; `slice_bot.py` plays over HTTP and SSE only).
- Never run with VOICE=kokoro (the Speaker is wired and tested with the silent engine).
- A spawned figure's walk-in from an edge; the hello does not list `players`; `map.exits` is not sent.
- A replayed cutscene repeats its fixed lines (and a `meet` scene its walks from where the figures stand).

## The notice is told with the first blows (lead's run recordings/mine/after1 [131]-[139])

**What went wrong.** Below the well Gorp noticed Nina and the fight started with the thieves first. `_noticed` asked
the DM to tell the notice before any die was rolled, with "They strike at once ... nobody can answer before the
blows". The DM told the blows itself: "His claws catch Nina across the knee", "Nina is down, knocked silly, and
misses the turn". Then the creature turn ran and the dice said Gorp missed; Nina stood at 1 of 9 all the time
(CLAUDE.md rule 1). Same day (rematch1 [89]) "Roman, the lane is yours: ..." called a turn and passed the lint.

**What changed.**
- `jobs._noticed`, a group that does not talk: start the fight and publish as before; then with a creature up no DM
  call is made. `creatures.run(work, opened=telling.opened(...))` plays the creature turns and puts the notice
  fact ("Nib and Gorp noticed Nina: the fight started where everyone stands.") and its plain line ("Nib and Gorp
  spot Nina. A fight!") first, so ONE tell has the notice and then what the dice did. `telling.creature_turns(facts,
  opened=True)` says the first fact is how the fight began, one short line, no question and no offer to talk. Every
  creature ask now also says "Tell a hit, a miss or anyone down only as its fact says."
- With a hero up (a rematch, or the initiative put a hero first): one tell through `telling.noticed` as before.
  The rematch words are unchanged; the other words lost "They strike at once ..." and say "Nobody has struck yet:
  tell no blow, no hit, no miss and nobody down", no question, no offer, never whose turn.
- `settle` after `after_move` and `arrive` needs no change: after the run a hero is up, so it runs no creature and
  tells nothing again. A fight that ends inside the run gets its aftermath (a second tell since the review below).
- Lint (LESSONS O4: words in an ask do not hold): `lint_shown.shown_problems(..., fighting=)` refuses, in a fight,
  a figure standing here (hp above 0, not down) told as down ("is/are/goes/went down", "Nina's down", not "down the
  well/to/into"), knocked silly/out/flat/cold/senseless/down/off her feet, out cold, down for the count, missing
  its turn, or falling to the ground/floor: "<Name> is not down: tell a blow and what it did only from the dice the
  game rolled." `lint_turns` refuses, in a fight, a piece that starts with a hero's first name and a comma and then
  says something is or are yours ("Roman, the lane is yours").

**Tests** (each failed before the code): `tests/table/test_notice_blows_told.py` (one tell with the notice first and
the real misses, no notice ask before the first roll, the plain lines, no creature run twice after `arrive` or
`after_move`, an aftermath when the thieves flee inside the run, the rematch as before, a talking group as before;
the settle and the rematch and talk cases are guards and passed before too), `tests/table/test_telling.py` (three
new), `tests/dm/test_dm_lint_down.py` (the three run lines, 20 down words, 16 that must pass, outside a fight, really
down, caught), `tests/dm/test_dm_lint_turns.py` (the run line, two more, three passes, outside a fight).

**The recorded lines** (a scratch script: 1046 distinct narrator lines of `recordings/**/beats.jsonl`, linted with
Roman and Nina standing in a fight): the down rule flagged 3, and in each the hero named was at 0 HP in the beat's
own state, so with the real state it flags none of them; the after1 [135] line is refused at Nina's real 1 of 9.
The new yours rule flagged 4 more lines, all turn calls in a fight ("Roman, the field is yours, ...", rematch1 [89],
[159], [180]).

**Not done.** Not played on a screen or with the live brain; [134] (a hit told with no dice, "claws catch Nina")
is not caught by the lint: only its cause, the ask before the dice, is gone.

**Review fixes** (14 confirmed findings, each checked again here; tests first, each seen failing):
- `creatures.run`: a down figure whose turn the run passes is a fact and a plain line of the run's one tell, after
  the blow that downed it (the stagehand's `end_turn(say=False)` returns the names and leaves the telling to the
  run). Before, the line "Nina is down, knocked silly, and misses the turn." was published before
  the tell, so the screen said Nina was down before the notice and the blow.
- `creatures.run`: the run is told while the fight is on, then `finish_if_over` tells the aftermath in a second
  call. Before, the fight was closed first, so the lint ran with no fight and the down rule was off for that tell.
  Cost: one more brain call when a fight ends inside a creature run.
- The down rule moved to `game/dm/lint_down.py` (lint_shown.py calls it in a fight). It now catches a name list
  ("Nina, Roman and Folio are down", "both go down"), a name after the verb ("Gorp knocks out Nina", "Down goes
  Nina!"), up to two words in a knock ("knocks poor Nina silly", "knocks Nina clean out"), crumples / collapses /
  keels over (not "to her knees"), unconscious, out of the fight, "Nina's out!", loses / skips a turn, can't act this round, sinks /
  tumbles / falls onto the ground, floor or rails, lays / puts a figure out or on the floor, and "goes down in a
  heap / at once / under / from", "is down on / by / there". A pronoun told down ("She is down", "knocks her out
  cold") is refused as "Nobody here is down: ..." when nobody here is down. It no longer refuses a dodge ("drops to
  the ground to dodge"), falling about laughing, "knocked out of the way", a climb ("goes down first / after Gorp /
  quickly"), "knocks down the pie / Nina's pie", or a figure healed in this answer told in the past ("who was out
  cold a moment ago", with hp_before 0). "Roman, Nina is down" refuses Nina only (a name list needs "and").
- `lint_turns`: "Roman, the lane's yours", "it's all yours", "the lane is now yours", "they're yours" are refused.
- A `say` before the reply's own `fight` or `attack` act is linted as in a fight (`game/dm/turn.py` `Trial.opens`,
  `lint(..., fighting=)`; `tests/dm/test_turn_say_before_fight.py`): the lead's fix after the review. "lies still" is left
  out of the down words (a figure may lie still to hide).

**Tests**: `tests/table/test_notice_blows_told.py` (a hero downed in the first run is told after the notice and the
blow; a fight that ends in the run tells its blows with the fight on, then the aftermath),
`tests/dm/test_dm_lint_down_review.py` (new, 85 cases), `tests/dm/test_dm_lint_down.py` ("Nina drops to the ground."
now passes; "Gorp knocks him silly." moved to the pronoun cases), `tests/dm/test_dm_lint_turns.py` (four more).
The recorded lines again: 1046 distinct narrator lines with Roman and Nina standing in a fight, 3 flagged, the same 3
as before (the hero named was down in the beat's state); none by the pronoun rule. A fourth, "Nina crumples to her
knees" (after-slice fight-framing-critic-1440 [157], Nina standing at 4 HP), is now a must-pass case.

## The difficulty at the table (docs/SPEC.md section 5a, 2026-11-15)

- **Command:** `difficulty {level}` (`game/table/level.py`, `POST /api/difficulty`): host only (403, "Only the host
  can do that."; `NOT_HOST` now lives in `game/table/errors.py`); a level outside story, easy, standard, hard is
  400 with the names ("There is no such difficulty: Story, Easy, Standard or Hard."). No phase, floor or fight
  check: it changes no figure and asks nothing of the DM, so it is allowed in the lobby, in play, in a fight and
  while the floor is closed. It sets `Game.difficulty` and publishes one state beat with `what: "difficulty"` and
  `level` (`Table.publish_state(**fields)`: the fields go on the beat). The same level again publishes a beat again
  (harmless: one more calm note).
- **A running job keeps it:** `seats.carry_owners` copies the level from the table's game into the job's older copy
  when the job publishes (as the host and the names), and `Work.publish` takes the table's level into the job's own
  copy at every publish, even one with no events, so creature turns that run on roll from the next turn at the new
  level (each creature turn starts with `work.busy`, which publishes). A roll the job already made stays as made.
- **New game keeps the table's level** (decision: it is the host's setting for the table, like the host itself;
  SPEC section 5a says only that a new game starts at story, which `setup.new_game` does for a server with no save).
- **Saves:** a lobby saved before the setting loads at story; a game in play saved before it loads at standard (its
  figures hold the numbers it began with; story would ease the thieves of a game begun after 18:55 twice, to AC 2).
  A saved lobby keeps its level when it takes today's content (`refresh_lobby` replaces only people, zones, quests).
- **Quiet list** (settled in the next section: `cue_names.TABLE`): the beat's `what` is not in `web/js/board/figures/cues.json` `quiet` yet (the page's file); the
  stagehand's `check_quiet` is not on this path (the table's own state beat, like the floor's). It belongs there with
  its reason ("the table's level changed: no figure moves; a foe's ac in the state reads it"), and then
  `tests/table/test_cue_names.py` can scan `publish_state(what=...)` too.
- Tests: `tests/table/test_difficulty_command.py` (host only, unknown level, lobby, play, fight, floor closed, the
  beat, the next roll, a job's publish, Work's copy, New game), `tests/table/test_difficulty_rolls.py` (roll beats and
  the snapshot's `ac`), `tests/table/test_table_lobby_refresh.py` (a saved lobby keeps its level),
  `tests/server/test_http_api.py` (the route).

## The difficulty: fixes after review (2026-11-15)

- **A level set while the DM answers** missed that answer's roll: `Work.answer` publishes (the only place the copy
  took the table's level) and then calls the brain with no lock, so the trial's attack rolled at the old level and
  every beat until the next publish showed the old level and the old foe AC (seen: Story's "against AC 7" and
  Nib at AC 7 after the host set Hard). Now the copy reads the table's level at every snapshot (`Work._view` sets
  `game.difficulty` under the lock before `table.view`) and just before every blow's roll (`Stagehand(level=...)`,
  carried by `fork()`; `stage_attack.attack` takes `stage.level()` before `resolve`; `Work._level` reads it under
  the lock). Commands and `recover` build their Stagehand on the table's own game under the lock: no `level`. A
  change in the instant between that take and a snapshot inside the same blow is not covered (no brain call there).
  Tests: `test_the_dms_roll_after_a_change_while_it_answers_is_at_the_new_level` (no fight: the turn cue's
  snapshot), `test_a_blow_in_an_open_fight_after_a_change_while_the_dm_answers_is_at_the_new_level` (no event
  before the roll: only the take before `resolve` catches it); both failed before ("AC 7" for "AC 14").
- **The quiet list:** the rule in docs/contracts.md section 3 now covers the beats the stagehand records; the
  table's own state beat (`Table.publish_state`) carries a `what` only for a name in `game/table/cue_names.py`
  `TABLE` (today `difficulty`), and `tests/table/test_cue_names.py` scans `publish_state(what=...)` against it.
  Decision: `cues.json` is the page's file and was not mine to change in this round; if the lead adds
  `"difficulty"` to its `quiet` list instead, `TABLE` and its test go and `check_quiet` covers it.
- **SPEC 5a against the code (old in-play save, New game):** the code is right and is unchanged (a game in play
  saved without the field loads at `standard`; New game keeps the table's level; see above). SPEC.md is not mine to
  change; the lead's line for its State bullet: "A new game starts at `story` on a server with no save, and New
  game keeps the table's level; a saved lobby without the field loads as `story`, a game in play without it loads
  as `standard` (its figures already hold the numbers it began with, so `story` would ease them twice)".

## The menu, the modes and the settings routes (docs/SPEC.md section 5b, 2026-11-15)

The table's side of the main menu. Files: `game/table/{campaigns,invite,choosing,lobby,shown}.py` (new),
`game/table/{setup,seats,commands,table}.py`, `game/state/{model,view,store}.py`, `game/server/http.py`,
`game/content/{model,load,check}.py` (the act's `cover`), `content/worlds/dappled-downs/acts/runaway-bestiary.json`
(`"cover": "art/cutscenes/runaway-bestiary/great-sneeze.jpg"`), `Makefile` (`play-lan`), `README.md`,
`tools/playthrough/{bot,slice,slice_bot,break_it}.py`. Tests: `tests/table/{test_menu,test_menu_saves,
test_campaigns,test_invite}.py`, `tests/state/test_mode_and_menu_state.py`, `tests/server/{test_http_settings,
test_bot_flow}.py`; brought along: `tests/table/{tables,test_commands,test_difficulty_command,test_director,
test_table,test_table_cli,test_table_saves,test_table_lobby_refresh}.py`, `tests/server/conftest.py`.

- **Phases.** `Game.phase` is `menu`, `lobby` or `play`; `Game.mode` is `solo` or `multiplayer` (the model's
  default, so a save from before loads as multiplayer). The menu is a Game too (`setup.menu_game`: id, world, act and
  zone `""`, no figures), so every screen keeps one snapshot shape and `v` keeps rising through it. A server starts
  with `setup.at_start(saved)`: a game in play goes on; a saved lobby, a saved menu or no save is the menu at the
  saved level (with its `v`, `seq` and host). `refresh_lobby` is gone: a saved lobby is no longer kept at all.
- **Commands.** `new {campaign, mode}` and `menu {}` are `game/table/choosing.py` (both host only through
  `seats.host_only`; both change game the way New game did: generation, voices dropped, beats reset, `v` + 1, saved,
  one state beat). The lobby's commands moved from `commands.py` to `lobby.py` (commands.py was 283 lines).
  `seats.claim` refuses in the menu ("No story is chosen yet: the host is choosing one.", 409) and, in a solo game,
  anyone but the host ("This is a solo game: only the host takes heroes. You can watch.", 403).
- **The snapshot** (`game/table/shown.py`, moved out of table.py, which was 299 lines): `mode` (state), `campaign`,
  `campaigns` (every phase, not only menu and lobby: the host's title offers New Adventure while a game is in play),
  `invite` (multiplayer lobby only, else null).
- **The invite** (`game/table/invite.py`, the old project's `invite()`): `serve()` tells the table where it listens
  (`table.listening(Address(DM_HOST, the bound port, DM_PUBLIC_URL, hub=bool(DM_GATE_KEY)))`, only when the table has
  `listening`); the Wi-Fi address is found once, with a UDP socket that sends nothing; `here` is null on the hub.
  A Wi-Fi friend is identified by their client id (their Host is not localhost). Chrome blocks the microphone on the
  plain-http Wi-Fi link: they type.
- **The settings routes.** `serve(..., settings=None)`; `Table.is_host(player)` decides who reaches the object: a
  non-host reads `{"host": false}` (the object is not called) and gets 403 on a change or test; with no object the
  host reads `{"host": true}` and the POSTs are 404. `POST /api/settings` answers `{"ok": true, ...view}`;
  `POST /api/settings_test` answers the object's reply as it is. No body is logged (a test sends a made-up key and
  reads the log).
- **Decision: a cover is optional in the loader**, and a cover that is named must exist (`check.cover_files`). The
  content check's test tree (`tests/content/tree.json`, not this builder's) has no cover, so "every act needs a
  cover" would fail it; to make it required, add a cover to that tree and flip the rule.
- **Decision: `new` with no campaign or mode is 400**, not "the act we have": a page that still sends `new {}` (the
  old story drawer's New game) is told "There is no such story. Choose The Runaway Bestiary."
- **Seen on screen:** nothing yet. The server side is proven by tests over the real table and the real HTTP server
  (`tests/server/test_bot_flow.py`: menu, multiplayer, solo, back to the menu); the two-screen slice
  (`python -m tools.playthrough.slice`) was not run here (the screens and port 8800 belong to the critic). Its
  `multiplayer_game` clicks the title's "Multiplayer" and the card's "Play this story" by their words, and falls back
  to `new` over HTTP (noted in the report) when the page has no such buttons.

## Fixes after the menu critique (identity, invite, playthrough server)

- **No sent reserved id.** `identify()` never hands a screen a reserved id: a sent client id `host` or `gate:...`
  is nobody (`NOBODY`), so on the hub `outsider("")` turns it away with 403 and elsewhere the API answers `NO_ID`.
  Before, `X-Client: host` through the tunnel or on the Wi-Fi was the host (settings, new game, takeover of
  `game.host` on subscribe) and `X-Client: gate:x` passed the hub gate without its key.
- **Second window only where it can connect.** `invite()["here"]` is offered only when the server listens on loopback
  or every interface (`THIS_MAC + EVERY_INTERFACE`); with `DM_HOST=10.0.0.5` it is None (guest.localhost goes to
  127.0.0.1, where nothing listens).
- **Playthrough server.** `tools/playthrough/server.sh` pins `DM_BRAIN=glm` (plain, not `${DM_BRAIN:-glm}`) and gives
  each run its own `DM_ROOT=<run>/root`: links to content, art, music, web and data/kokoro, and a real `data/` for
  settings.json and the voice cache. A `DM_DATA` variable in game/config.py (the settings builder's file) would be
  simpler; until then the links do it.
