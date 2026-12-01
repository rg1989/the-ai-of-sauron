---
name: checking-the-board-on-screen
description: Use when a change shows on the board (a zone, set, wall, light, figure, hover or cursor) and you are about to call it done.
---

# Checking the board on screen

Done means you looked, close up, from several sides (LESSONS O31). Never the owner's Chrome, never a screenshot of the
main display (O29, O30). One headless screen per agent, stopped when you are done (R1).

## 1. Serve the pages

- Dev pages without a game: `uv run python tools/devserve.py` (port 8810, no cache).
- Or the real game, which also serves `/dev/`: `tools/playthrough/server.sh <run>` (port 8800).

## 2. Start one screen

```
node tools/eye.mjs start 9397                 # refuses when the cap is reached: wait, never raise the cap
node tools/eye.mjs go "http://localhost:8810/dev/board.html?zone=thimblewick" 9397
node tools/eye.mjs eval "window.boardReady || window.boardError || 'loading'" 9397
node tools/eye.mjs logs 9397                  # console errors first; "loading..." for ever is a fault (R6)
```

When `recordings/eye-remote.json` exists the screen runs on that machine (R15); pages of this Mac reach it through
SSH. `art/` is copied when a screen starts and code before every `go`: after you change a painting or model, start
the screen again, and give a new painting a new file name (R13). Reload after every edit of the tree (R4).

## 3. The dev pages

`web/dev/board.html` (a zone, no game). Query: `zone` (thimblewick, underburrow), `at=J26` (camera aim),
`yaw`, `tilt` (degrees), `across` (squares across the view), `open=I12` (a hero stands there: the building opens),
`doors=I15,U28` (open doors), `hover=I15` (as if the pointer were on that square's thing), `fog=9,11,6` or
`fog=9,11,6,known`, `post=0` (no soft focus). In the page:

```
node tools/eye.mjs eval "look({at: 'J26', yaw: 90, tilt: 40, across: 10, hover: 'J26'})" 9397
node tools/eye.mjs eval "fog('9,24,6')" 9397          # fog('') clears it
```

`web/dev/figures.html` (the slice cast in a row, a box in front of two of them for the silhouettes);
`?catalog=fixtures` reads `web/dev/fixtures/`. `window.figs`: `figs.view('row' | 'box' | 'behind' | 'top' | <id>)`,
`figs.play(cue, id, extra)` (walk, attack, hit, miss, drop, pick_up, give, flee, burst, spawn, travel, emote),
`figs.speak(id)`, `figs.turn(id)`, `figs.down(id, true)`, `figs.freeze(ms)` then a shot, `figs.thaw()`,
`figs.board.errors()`. Wait for `figs.ready`.

In the real game `window.dm` does the same: `dm.look([9, 22], 0, 26)`, `dm.point([9, 25], 0)`, `dm.tip()`,
`dm.pointFigure('nib')`, `dm.errors()`, `dm.fault()` (list in `web/js/play/probe.js`).

## 4. Look from several sides

```
node tools/eye.mjs shot recordings/<task>/well-y0-close.png 9397 1440 900
```

- Each thing you changed: yaw 0, 90, 180, 270; tilt low (about 26) and high (about 70); close (`across` 6) and at
  play distance (`across` 16). Wait a few seconds after a camera move: the remote screen draws slowly.
- Beside a hero for size; its neighbours; with doors open and shut; inside and outside a building; in the fog.
- Open every PNG and judge it at close range. Then hand the shots to an independent critic (R14).
- A cursor is not in a screenshot (R17): `eval "document.querySelector('canvas').style.cursor"`.
- Behaviour (paths, refusals, who is hidden) is checked in the real game, not the dev page (O17).
- When the change touches play, also run a two-seat game (skill `playing-two-screens`): shots alone are not done.

## 5. Stop

```
node tools/eye.mjs stop 9397
```

Stop your dev server too. Report the shots by path, what you saw, and what is still not good.

## Good looks like

No error in `logs` or `figs.board.errors()`; every figure is its own model, centred on its base; a covered figure
shows as its own model through scenery; hover lights the thing from within with its name; nothing floats or stands
inside a set; the critic's list is answered.

## Mistakes already made

R1 (screens left running), R4 (judged a page opened before an edit), R6 (a silent "loading..."), R13 (a remote
browser kept the old painting), R48 (it kept an old model too, for an hour, after a stop and start: give a changed model a new file name), R14 (21 problems after "done"), R17 (looked for a cursor in a screenshot), R23 (the
dev page's round fog hid a fault of the real fog: judge fog, sight and hover on the play screen with a real game),
R31 (a shot at another size showed plates in the wrong place: measure in the live page before fixing a look), R32
(a figure half off the screen lost its plate), R33 (a threshold cost made plates flip), R34 (new door parts gave
away a secret door; a light too faint in play), R35 (a capped shader value: test what the shader receives), R54 (a light bright enough for the post glow came out
blocky; an upright light cut a leaning tree card in a line: hover a way out and look close; `post=0` tells the post
pass's faults from the scene's).
