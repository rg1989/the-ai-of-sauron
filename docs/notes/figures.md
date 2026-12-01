# Package: the figures (everything that stands and moves on the board)

`web/js/board/figures/*.js` (35 modules), `web/dev/figures.html`, `web/dev/mini-stage.js`, `web/dev/fixtures/`,
`tests/js/figures-*.test.mjs` (11 files, 97 tests: pure modules; cues.js with a fake board). Nothing added to
`game/`. Screenshots of every check are in `recordings/figures/` (git-ignored).

## What works (seen on screen at close range)

- All 12 of the slice's cast load from `content/catalog/figures.json`, stand centred on their base, face their
  `facing` (dev page: the camera), play idle / walk / attack / hit / fall (rigged) or hop, breathe, shake, tip
  (static); Folio hovers (`moves: "fly"`). A model that does not load, an unknown model key, item, skin, size or
  use is an error in a red box over the canvas (and a rejected promise), never a picture.
- Props ride on the bones the entry names (`bones.right/left/head/back`), any figure, any slot; static models
  carry them at `designs.js OFFSETS` (an entry may set `"offsets": {"right": [x, y, z]}` in figure heights).
  Nib holds a pie in each hand, Gorp one, Roman his staff, the kobold a sword (`nib-pies.png`, `kobold.png`).
- X-ray: every mesh of a figure and of its props has a twin (shared geometry and skeleton) in its side colour,
  `GreaterDepth`, no depth write, `ORDER.xray`; the box stays solid and covered figures show as their own
  silhouette (`xray-speaking.png`, `snikk-down.png`). Figures and props are opaque at `ORDER.figure`.
- Cues: walk, attack (move by `use`), hit (flinch, red flash, sparks), miss (swish and a dodge), drop (the prop
  leaves the bone and falls onto the square, then is that ground item), pick_up, give, flee (runs the path, then
  dives into the exit), burst (drops what it holds, pops into 18 paper pages that fly into Folio), spawn, travel,
  emote, turn. Speaking: cyan ring, raised plate with a sound mark, pulsing silhouette.

## Interface

`makeFigures(stage, catalog)` from `web/js/board/figures/index.js` returns:

- `sync(snapshot) -> Promise`: figures and ground items of `snapshot.zone` (status `gone` not shown). A figure a
  cue is playing is left to it. One that leaves the snapshot with no cue fades out with a console warning (one
  whose model is still loading is never placed). A new zone removes every figure of the old one at once.
  Down is not a snapshot field: a figure at 0 HP lies down (`sync-plan.js downOf`), except a creature of the
  other side (kind not `person`, side not hero/friend), which is caught and bursts.
- `cue(beat) -> Promise`: plays one cue beat, then syncs to `beat.state` itself. **Call `cue(beat)` for a cue beat
  and `sync(state)` for every other beat that carries a state.** Rejects on a beat it cannot play, but only
  after it has synced `beat.state` (its figures re-armed from it): the board never stays out of step.
- `speaking(id | null)` while a line plays (an id not on the board logs an error); `turn(id | null)` with
  `state.fight?.current ?? null` on each state.
- `figureTop(id) -> {x, y} | null` (CSS px over the head, from the last frame), `pick(px, py) -> id | null`,
  `hit(px, py) -> {kind: "figure", id, cell, depth} | null` (pass it to `board.addPick`), `errors() -> [text]`,
  `clipOf(id) -> role | "" | null` (for checks), `dispose()`.
- `stage`: `{scene, camera, renderer, canvas, onFrame(fn) -> off, project(x, y, h) -> {x, y, ppu, depth} | null,
  size() -> {w, h}, room}`. The board's stage fits; `room` (or null) lights figures, props and ground items through
  `diorama/room-light.js roomLit`, read when each is made: load the zone before the first `sync`.
- `catalog`: `{figures, skins, items}` as in `content/catalog/`. Figure entry keys read: `file, front, size, tall,
  moves, clips, bones, hide, offsets?, emotes?`. Skin keys: `model | build (staff, bow, dagger, pie, none), tint,
  lean, length, grip, rest (up|forward|side|flat), crystal`; `hand` is not read (the snapshot's holds name it).

Beat fields each cue reads (the rest of the beat is ignored):

| cue | fields |
|---|---|
| walk | `who, path` (cells; the last is the goal) |
| attack | `who, target, use` (staff, axe, blade, dagger, bow, thrown, food, spell, claws, bite, slam, shield, unarmed); resolves at the blow (a shot, throw or spell: on arrival) |
| hit, miss | `who` (the one struck), `by` |
| drop | `who, item` (the ground item id in `state.ground`); the hand whose item left, else out of the pack |
| pick_up | `who, item` (a ground item on the board); the hand that now holds it, else into the pack |
| give | `who, to, item?` (item id); the giver's hand that let go, else out of its pack or stock (Maple) |
| flee | `who, path, exit` ([x, y]) |
| burst | `who`; new ground items in `state.ground` matching what it held are its drops |
| spawn | `who` (in `state.figures`), `path?` (from the edge or door to its square; no path: it grows in) |
| travel | `who` (an id or a list) |
| emote | `who, emote` (laugh, cheer, clap, wave, bow, dance, yes, wow, think, sing, cry, angry, scared, jump), `seed?` |
| turn | `who` or null |

## Decisions

- One body: the GLB. No sprite, card or fallback; materials stay opaque and switch to transparent only while a
  figure fades out (its twins hide then). Fixed a trap: a fade must never touch a twin (its material is shared).
- The silhouette is the side colour at 0.72 (CustomBlending, so it stays in the opaque list); overlapping limbs
  show a little darker. Hero blue, friend green, foe red, neutral cream; the speaking one pulses cyan.
- Clips play in place (hips and top bones pinned); a long attack or hurt clip plays only its span. Roman and Nina's
  emote clip files give `chop, shoot, box_01, box_02, pitch_baseball, cast_a_spell`; any other rig plays its own
  slash; a static figure lunges. Emote and attack clips load with the model (awaited), so every screen plays the
  same move.
- Flat props (pies) are carried in front of the hand and out from the body, so they never cut into it. Things on
  the ground lie 0.3 squares off the middle of their square (a figure standing there does not hide them), length
  times 1.2 squares long.
- Every effect's shaders are compiled at start (`warm-up.js`): a first blow compiled mid-fight stalled seconds.
- Ported and trimmed: models, clips, motion, slump, stand, route-walk, model-body (split into model-body,
  body-clips, figure-move), gear (attach, props, designs: generalised), hide-parts, emote clips and moves,
  attack moves (keyed by use), labels, vfx parts/textures/impacts/attacks (only what hits, misses, the burst
  need). Dropped: sprite bodies, ghost, quality switch, trip, grow-on-level, trails, spectacles, pick masks.

## For the content builder (content/catalog)

- **Gorp's rigged model has no pie on his palm** (looked from three sides, and after his held pie dropped:
  `gorp-hands.png`, `gorp-hands2.png`, `gorp-dropped.png`). `"hide": []` is right; the basket of pies on his back
  is mesh. No capsule is needed.
- **Nib's rigged model wears round green-lensed goggles** on his face (`close-nib.png`, `nib-pies.png`). His
  `looks` should say so, or the lint will refuse "goggles" while the board shows them.
- Roman's manifest capsule leaves a sliver of the crystal by his head. This one removes it:
  `{"from": [0.05, 1.11, -0.44], "to": [-0.308, -0.527, 0.371], "radius": 0.04, "end": 0.3, "end_radius": 0.1}`.
  The cut leaves an open seam down his back (no mesh behind the staff), seen only from behind.
- Add `"emotes": ["art/models/runaway-bestiary/roman.emotes-1.glb", ... "-8.glb"]` to Roman and Nina (same for
  nina): without it they slash with every weapon and emote as figurines.
- The tinted shield reads as a dark wooden plate, not a pie (`content-catalog.png`). A built pie reads as one:
  `"pie-berry": {"build": "pie", "tint": "#8a1f3a", "length": 0.3, "grip": 0.5, "rest": "flat"}` (the tint is
  the filling; gooseberry: `"#7f9a3a"`). `web/dev/fixtures/` uses it.

## Not done

- Pages fly to the figure `folio` (else a model key ending `/folio`, else up). No talk gesture while speaking.
- A give from the ground is a `pick_up`. A spawn with no path grows in on its square (review item 5).
- Not tried on screen: a quadruped (giant badger, walk clip only), a flier's fall (Huffington), large figures.
- `figureTop` and `hit` read the last frame's camera: right after a camera jump they are one frame behind.
- The dev page reads `content/catalog/` by default; `?catalog=fixtures` reads the fixtures (built pies, Roman's
  tuned capsule, emotes). `window.figs.freeze(ms)` / `thaw()` stop the clock for a screenshot of a moment.

## Review fixes (second round)

1. Fixed: give/drop from a pack or stock (no hand changes) is a new prop of the item's skin at the right hand
   (`cue-rules.js gaveSlot, givenHeld`; `cue-things.js freshProp`): `fix-give-stock.png`, `fix-drop-pack-mid.png`.
2. Fixed: a cue that throws still syncs `beat.state`, its figures re-armed from it (`fix-failed-cue-syncs.png`).
3. Fixed: `downOf(snap)` (attack.py `_harm` + catch.py `catchable`); dev `figs.down` sets hp 0 (`fix-down-hp0.png`).
4. Fixed: a load whose id left `r.loading` places nothing (resolves null); both repros checked, no body at 0,0.
5. Real, not in this package: the walk-in needs the zone's walls and doors, which only the server knows. The
   board walks any path it gets. **For engine/stagehand**: in `stage_things.spawn`, plan a path with
   `game.rules.walk` from the nearest walkable edge square or door to `spots[0]` and emit
   `stage.cue("spawn", who=fid, path=[[x, y], ...])` (first cell: where it appears; last: its square).
