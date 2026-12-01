# Sight, hostility and action cursors (2026-11-14)

The owner's points "Darkness and fog of war", "Who is hostile, and enemies that see you", "Hovering over anything I
can interact with" and "Moving together" (docs/feedback/2026-11-14-owner-on-the-board.md), by the rules of
docs/SPEC.md section 8a. Run: `recordings/sight/a/` (git-ignored; real server, live GLM, VOICE=off, two muted
screens on the far machine, shots `NN-*.png`).

## 1. Sight on the server

- `game/rules/sight.py` (pure): the eyes are every standing hero and every figure that follows the party; a square
  is seen within the zone's `light` (as the crow flies: dx² + dy² <= r², the circle the board draws) in a clear
  line. `seen`, `known` (Game.known per zone, saved, plus what is seen now), `remember`, `fog` (hex, one bit a
  square, row by row, first square in the high bit), `in_sight` (figure ids). Cached per (zone, eyes, doors).
- `game/rules/grid.py line_of_sight` now also refuses a line that slips through a corner where two blocking squares
  touch (the octagonal Inkwell Tower leaked through every diagonal step of its wall); a blocking end square is
  still seen from that corner (a room's own corners). Notice, the enemies' sight and the fog share it.
- Kept: `Stagehand.record` and `Table.publish/publish_state` call `sight.remember` before every snapshot, so after
  every move, door, arrival and fight step the known squares grow.
- Snapshot (`game/state/view.py`): only the figures in sight (heroes and followers always) and the ground items on
  seen squares; `map.fog {seen, known}`; foes carry `sight`. The `hidden` mark and `game/rules/inside.py` are gone:
  a figure in a shut building is simply not seen (one notion). Decided: seen through an open door is seen.
- DM: the BOARD lists only figures in sight, places/sets/exits on known squares and says "Only what the party sees
  is listed ... walk them into sight first"; WAYS list only seen creatures. The lint refuses a line by a figure not
  in sight: "X is out of sight: walk them into sight first." The lint's scene treats an unseen figure as not here
  (a narrator line cannot have it act where the heroes look). A meet cutscene fires only once the person is seen.
- A hero walks only to known squares (`Stagehand._known_goal`, also in a fight): "You have not seen that place yet."
- A walk cue nobody can see (a figure out of sight on squares out of sight) is not sent (`stage_moves.seen_walk`).
- Cutscenes: after the stage walks, every speaker not in sight walks toward the nearest hero until seen
  (`Stagehand.into_sight`), all together.
- Opening checked: inside the tower the heroes see the room (and its walls and shut door), not the village
  (`tests/table/test_sight_table.py`, `tests/slice` and shot `01-tower-room-host.png`).

## 2. Enemies see you

- `Figure.sight` / `Person.sight` from the act entry (`"sight"`, else the kind's, else 4).
- `game/rules/watch.py`: the watch of a figure is its group (a foe without one is its own). `stop_at`: a hero's
  walk outside a fight ends on the first square a hostile on watch sees (in a clear line, doors opened on the way
  counted) that a walk may end on. Decided: a hostile that already sees the start square stops nothing (the notice
  after the walk decides). `game/rules/walk.py` applies it, so every hero walk (click, DM, walk-up to the well,
  pick-up walk) obeys it; the travel command does not travel when its walk-up was stopped (the fight starts).
- `notice.py` uses each figure's own sight radius and the circle; `jobs._noticed` starts the fight with
  `first=` the hostiles that see a hero: `fight.start(..., first)` orders them first by their own initiative,
  then everyone else by initiative; an `opener` (a hero's blow) still goes first. Hostiles with `talks` speak.
- Live (run a): Nina's walk to L20 stopped on K19, 4 squares from Nib; the order was Nib, Gorp, Nina, Roman and
  the kobolds struck first (`06-kobolds-first-{host,guest}.png`).

## 3. Hostility on the board (web/js/board/figures/)

- `rings.js`: `RING_COLOURS` red foe, green hero/friend, yellow neutral (the base ring with the health arc); a
  bright inner ring under each of my heroes (`figures.mine(ids)`, fed by `ui/board-view.js`); a hostile under the
  pointer shows its sight radius as a faint red disc with a brighter rim, eased in and out (radius = `sight`).
  Plates and covered silhouettes keep their old side colours (hero blue): not asked, not changed.
- `sync-plan.js`/`roster.js`: a figure that leaves a snapshot with a fog fades out quietly (no warning, no burst,
  no flee look); one seen again before its fade ends fades back in; a figure that appears fades in (`appear`).
- Shots: `01-tower-room-host.png` (green rings, Roman's inner ring, the Professor yellow),
  `05-hover-nib-red-radius-host.png` (red rings, the red radius, the sword label), no console warnings in the run.

## 4. The play screen and the fog

`ui/board-view.js syncStep` passes `state.map.fog` to `board.setFog` when the board has it (it does now:
`web/js/board/index.js`, the board builder's); guarded with `typeof` for an older board.

## 5. Action cursors

- `web/js/ui/cursors.js`: one registry `ACTIONS` (attack, talk, door, pickup, look, go, walk, no, and heal without
  an icon yet); `actionOf(found, {state, seat, attack})`; `cursorOf` gives `url(/img/cursors/<a>.png) x y,
  <keyword>`; `iconOf` the 48 px icon for the label. Not my turn in a fight, or my blow spent: no. A watcher: the
  plain cursor. `ui/walkable.js` (tiles, blocked squares, known fog) decides walk / no on the ground;
  `board-view.hoverAt` answers `{kind: "ground", cell, walkable}` when nothing else is under the pointer.
- `hover-text.js` returns `{name, hint, action}`; `hover-label.js` sets the cursor and shows the icon beside the
  name (`#hoverTip img.act`, `web/index.html`, `css/hover.css`).
- Decided: a click on a foe outside a fight attacks it (the sword; SPEC 8a "a hero whose attack started the fight
  acts first"); before, it put "Gorp, " in the text box. Talking to a foe is typed.
- Icons: one Gemini sheet (gemini-nano-banana-2.1, 2K, 3x3 on magenta, `recordings/sight/cursor-sheet-1.png`),
  cut by `tools/playthrough/cut_cursors.py` (key out the magenta, trim, square, premultiplied shrink) into
  `web/img/cursors/<action>.png` (32x32) and `<action>-48.png`. One try, about $0.06 (docs/spend.md). Crisp and alike
  at 32 px on dark, light and green (`recordings/sight/cursors-check.png`): no SVG fallback needed.
- Checked live on the screens (cursor style and label): talk (Professor, Folio), door (tower door), look (lectern),
  walk (room floor), no (outside the known room, my own hero, a foe on another's turn), attack (Nib, Gorp), pickup
  (a dropped pie, `07-hover-pie-host.png`), go (the old well). A headless screenshot does not draw the pointer, so
  the cursor itself is read from `canvas.style.cursor`, not seen in a picture.

## 6. Moving together

- `stage_moves.walk_together` / `Stagehand.walk_together(steps, budget, skip)`: each walk planned on a fork in turn,
  one walk cue: `who`/`path` for one figure, `moves: [{who, path}]` for several; a refusal changes nothing unless
  `skip` is given. The hero's walk and its followers are one beat; a cutscene's stage and after walks and the
  walk-into-sight are one beat each. In a fight a creature walks alone on its turn.
- Board: `cue-rules.js movesOf/whoList`, `cues.js` plays every path at once, the beat ends with the longest;
  `framing.js` follows my hero's walk or the longest, and never a walk out of sight (the camera followed the toll
  kobolds into the dark after the toll gate: fixed after `10-after-toll-gate-host.png`, not looked at again);
  `board-view.cueCap` uses the longest path.
- Live: the toll kobolds walked up together (beat 129) and back together (137), `09-toll-gate-host.png`.

## Tests

`tests/rules/test_sight.py`, `test_watch.py`, `test_notice.py` (sight radius, circle), `tests/table/
test_sight_table.py` (snapshot, BOARD, lint, known walks, group walks, into sight, hidden walks), `tests/slice`
(tower room only, kobolds unseen, the walk stopped at their edge and the kobolds first, the toll kobolds in one
beat). JS: `cursors`, `figures-moves`, `figures-sync-plan`, `framing`, `clicks`, `hover-text`. Test helpers:
`tests/table/real_world.real_game(known=True)` knows the whole zone by default; the DM fixture zone has light 40.
Suites: pytest 1106 passed, node 507 passed, content check sound, ruff/eslint/prettier clean on my files.

## Not done / still wrong

- The playthrough scripts (`slice.py`, `slice_bot.py`, `break_it.py`) now walk to the tower door first; not run.
- The board's own dev sight (`diorama/fog-bits.js sightOf`) lacks the corner rule (board builder's file).
- Gorp, fled to the Underburrow, stands beside the ladder when the party arrives (noticed already, no new fight).
- The heal action has no icon of its own (pointer).
