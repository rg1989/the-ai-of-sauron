# Wiring: the real game on two screens

The real server (`python -m game`, VOICE=off, live GLM brain) played on two muted headless screens (host
`localhost:8800`, guest `guest.localhost:8800?client=guest-1`) on the far machine through `tools/eye.mjs`, driven
by `tools/playthrough/slice.py`. Runs are in `recordings/wiring/<run>/` (git-ignored): two shots a step,
`report.md`, `beats.jsonl`, `moments-<screen>.jsonl` (what each screen showed as each beat began). Best full run:
**`recordings/wiring/s6/`** (all 11 slice promises held, every section 8 check held); `s8/` is the last run, after
the fixes below. Shots named `NN-<step>-<screen>.png`, held lines `NN-lineSEQ-*`, rolls `NN-rollSEQ-*`.

## What works on screen (the 8 points)

1. **Lobby against the real server.** Both pages adopt their id (host by Host header, guest from `?client=`), the
   `ready` list shows as cards with portraits, each takes a hero on screen (a click on Take), "At the table: Roman
   (host), Nina", the guest reads "Roman begins the game...", the host clicks Begin. `s5/02-*-host.png`,
   `s6/02-the-guest-takes-nina-on-her-screen-guest.png`.
2. **Opening.** Prologue and opening as subtitles (sound tags such as `<short pause>` no longer shown), the title
   card with its backdrop (`s3/03-cutscene13-host.png`), then the board in the open Inkwell Tower with the
   Professor, Folio and both heroes; every figure line marks its speaker (ring, raised plate with sound bars,
   name in the subtitle): `s3/03-line15-host.png`, `s1/03-line13-guest.png`. The story log fills (drawer).
   report.md "Who speaks": 18 of 18 lines marked on both screens in s3.
3. **Walking.** A click on the ground walks my hero (the script pans the camera first when the square is off
   screen, as a drag would); the tower door opens, the roof is up while a hero is inside, the camera follows,
   Folio follows: `s2/04-roman-walks-out-of-the-tower-a-click-host.png`.
4. **The fight in Well Lane.** The thieves notice; strip and turn bar on both screens with the same current
   fighter (`s6/06-turn-bar-both-screens-{host,guest}.png`); End turn there all my turn and works before acting;
   typed "I pass my turn" ends it; the **attack bar** lists the hero's attacks (uses left for spells, first chosen,
   a click chooses another, a click on a foe uses it, a heal on a friend): `s1/07-turn-bar-both-screens-guest.png`,
   `s2/11-line93-host.png` ("magic missile (1 left)" chosen). Roll cards: `s1/10-roll79-host.png`. A hit flinches
   and drops a pie onto the square (pies lie in the lane, `s2/11-line93-host.png`); a caught kobold bursts and is
   struck through in the strip; the one left alone flees down the well (beats [97]-[100] in s2). A `toast` beat
   now shows as a toast (unit test; no brain failure happened live to see one).
5. **The old well.** A click on the well asks "Go down the old well? The whole party goes."
   (`s6/17-the-question-host.png`); Go: both heroes and Folio arrive beside the ladder, the Underburrow loads, the
   toll-gate cutscene plays with Snikk, Fizzwick and Nubbin walked up to the party and walking back after it
   (`s6/18-line103-host.png`; `s7/after-underburrow-host.png` after the badger fix).
6. **Covered figure.** Camera low behind the old well: the well stays solid and Roman shows through it as his own
   model: his texture lit flat, mixed half toward hero blue (`web/js/board/figures/xray.js`, now per source
   material; speaking: brighter, beating cyan). `s1/covered-b-zoom.png`, `s6/16-covered-yaw0-tilt26-*.png`;
   Roman behind the Underburrow ladder: `s7/after-underburrow-host.png`.
7. **Plates and the error bar.** A plate hides when its figure is off the canvas, and when it would sit under a
   page part marked `data-keep-clear` (zone title, initiative strip, thinking mark, the subtitle's words). The
   board's error box moved to top centre under the strip (no longer over the party cards), each error once, capped
   at 30vh. Before: `s1/10-roll79-host.png` (Professor's plate over the strip); after: s3 onwards.
8. **Balance.** Nib and Gorp have their own claws (+2, 1d3, pack tactics, 5 HP, AC 12). Content check sound,
   content tests 112 passed. Live: 1 of the 7 later fights still downed Nina (s1: a crit for 5, then 2 and 2
   against her 8 HP); none downed both heroes.

## Changed (web, tools, content, and two small server fixes after fix:integration was done)

- `net/me.js` `pickClientId` (`?client=`); `play/player.js` toast beat; `ui/attacks.js` (new) + turn bar attack
  row + `ui/clicks.js` chosen attack / heal; `ui/spoken.js` (sound tags out of subtitle and log);
  `board/retry.js` (a failed model fetch is tried once more); `board/figures/bone-name.js` (catalogue bones with
  `::` such as the giant badger's `tripo::Head_1` are found under three's cleaned name: the Underburrow showed a
  wall of red errors before); `xray.js`, `labels.js` as above; `board/controls.js` survives a scripted press.
- `play/probe.js` + `play/holds.js`: `window.dm` for scripted looks (state, clicks at a square or figure, camera,
  hold a line or roll until shot, per-beat "moments"). Nothing happens unless a script calls it.
- `game/table/table.py`: the lobby snapshot has `players: [{id, name, online, host}]` (test in
  `tests/table/test_table.py`). `game/table/commands.py`: `travel` from afar outside a fight walks the asking hero
  up to the exit first (two tests in `tests/table/test_commands.py`): the well's model covers every square a click
  could reach within 2 of J26, so a click on it never worked from the lane.
- Tests: all node tests pass (447 at the end; new: me, attacks, spoken, board-retry, figures-bone-name;
  player, clicks, turnbar extended); pytest 1019 passed. eslint/prettier/ruff clean on my files; all files
  under 300 lines.

## Still wrong

- **The far machine flakes.** Module or model fetches through the eye proxy sometimes fail (a page loads without
  its board, or without its scripts); once a renderer hung after the Underburrow load (s7, swap 9 GB in use, other
  agents' screens and ffmpeg running). play.py now reloads a screen whose board faulted, whose scripts did not load
  or that hangs, and notes it in report.md; the board retries a failed model once. The last slice run (`s8/`)
  lost to it: the host page faulted five times at Begin (kit models and textures cut off), so its board was
  half-loaded, it marked 7 of 18 speakers and its click on the well did nothing; travel and the toll-gate did not
  happen there. A texture or a kit JSON that fails is not retried (that code is in `diorama/`, see next point).
- The tower's open doorway is a flat bright orange double arch (`diorama/doorglow.js` DOORWAY_STRENGTH), reads as
  a sticker. Not changed: another agent was editing `web/js/board/diorama/*` during this work (new `wall-plan.js`,
  `wall-graph.js`, `slab-shape.js`; `house-doors.js` and `house-walls.js` had eslint errors at 21:01). I left the
  diorama alone.
- A plate of a figure hidden inside a closed building (the Professor in the tower) floats over the roof.
- "Who speaks" can miss a line on a screen whose camera is still easing to an off-screen speaker when the moment is
  taken (250 ms): s6 host 21 of 25. The plates themselves were seen right in the held shots.
- An unnamed third client `c-0fc01ecf7e7e` sits in every lobby ("At the table: ..., c-0fc01ecf7e7e"): a page of
  another session on the far machine keeps its stream open to port 8800.
- break_it.py ran once (`b1/`): the invented "kobold in the bush" was answered as a sparrow (no figure made), the
  guide ask brought no spawn (the DM pointed at Crumpet the badger instead). Its "Roman tries to leave alone" came
  before the fight, so with the travel walk-up the whole party went down the well at once, as SPEC 7 says, and
  the rest of the script ran in the Underburrow. The script now tries to leave alone inside the fight; not run
  again. Not looked at: a spawned guide going down the well, real mouse input (clicks are synthetic pointer events
  at the projected square, after checking with `dm.pick` that the square is not hidden behind scenery).

## For the server

- Lint lets invented props through: s1 [51] "Gorp scampers up beside his boss, ladle swinging." and [104] "Gorp's
  ladle cracks Roman smartly across the shins." Gorp holds a pie; no ladle is on the board.
- Content: Thimblewick's well model covers I24-K26 but only J24-J26 are blocked, so a hero can stand at I24/K24
  inside its stone plinth. The Professor's square overlaps the hankie heap set (`s3/03-line15-host.png`: he stands
  inside the heap).
- Narration tells whose turn it is: s2 [71] "Nina's turn, with two pie-snatchers squaring up to her." and s3 [75]
  "Roman — the pie thieves have Nina cornered. What will you do?" (the turn bar already says it).

## How to start a two-screen look

```
tools/playthrough/server.sh <run>                         # port 8800, VOICE=off, saves in recordings/wiring/<run>/
uv run python -m tools.playthrough.slice --run <run>      # or break_it; screens 9395 (host) and 9396 (guest)
tools/playthrough/server.sh <run> stop
```

By hand: `node tools/eye.mjs start 9395`, `go "http://localhost:8800/?mute=1&speed=6&name=Roman" 9395`, then
`eval "dm.latest().fight" 9395`, `eval "dm.click([10,17])" 9395`, `eval "dm.look([9,22], 0, 26)" 9395` (yaw 0 is
south looking north; tilt 25-90 degrees, 90 straight down), `shot <file> 9395 1440 900` (wait a few seconds after
a camera move: the far screen draws slowly). Stop the screens when done (`node tools/eye.mjs stop <port>`).
