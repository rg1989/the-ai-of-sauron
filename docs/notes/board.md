# Package: the 3D board without figures

`web/js/board/{stage,camera,controls,ground,marks,light,pick,index}.js`, `web/js/board/diorama/*.js` (41 files),
`web/dev/board.html`, `tests/js/board-*.test.mjs` (22 files, 194 node tests; `board-steps` is the play screen's).
Ported file by file from the old `web/js/board3d/`; every file is under 300 lines and lints clean.

## What works

- `web/dev/board.html?zone=thimblewick` (or `underburrow`) shows the zone on a full-window canvas. Seen on a muted
  headless screen (`recordings/board/*.png`): the Inkwell Tower closed and open (round room, bookcases, hearth,
  lectern, hankie heap, the double door standing in the sunk wall, swinging open with a warm doorway), Well Lane with
  the old well on its stone ring, the bakery open (oven, barrels, pie cots, iron pie), the market (stalls, maypole,
  stage, bell, statue, boats, river), the Underburrow (rock walls with their painting, the chasm with hanging cliff
  faces, the toll bridge, booth and gate, glowing crystals, the ladder in its exit ring at D10, Gilda's office).
- The painted cards are plants only (trees, bushes, flowers, ferns, grass, hedges, reeds, mushrooms). Every other
  piece a zone or the trim puts down is 3D (`solids.js`, `forms.js`): fences and a gate along their railings, a
  trough, a bird bath, a haystack, carts, wood piles, ladders and signs against walls, planters and pots as 3D boxes
  with their flowers on top as plant cards, the Underburrow's crystals (kit sets, glowing, on the top of the rock),
  rubble and stalagmites. Pointing at "Loose rubble" (V6) names it. Seen in `recordings/board/fix-*.png`.
- Query flags: `open=I12` (a hero stands there), `at=J26`, `yaw=`/`tilt=` (degrees), `across=` (squares across),
  `doors=I15,U28`, `post=0`. Hover names what is under the pointer; a click logs it. `window.board` is the API.
- Controls: left or middle drag pans, right drag (or Alt+drag) turns and tilts, the wheel zooms to the pointer,
  Q/E turn 45 degrees (never while an input or textarea has focus).

## Interfaces (for the figures, the play screen and the cues)

`makeBoard(canvas, opts)` from `web/js/board/index.js`. The canvas fills its parent element.
`opts: {world = "dappled-downs", post = true, hover = true, onClick(hit, button), onHover(hit | null)}`.
- `stage` (below); `load(zoneId) -> Promise<zone | null>`: fetches `/content/worlds/<world>/zones/<id>.json` and the
  kit, builds everything, opens the camera on the middle of the zone (north up, 55 degrees, 16 squares across);
  rejects with an error naming any missing zone, recipe, piece, set, model or painting; `null` when a later `load`
  overtook it. The scene is hidden while a zone builds.
- `setOpen(heroCells)`: `[[x, y]]`, the cells of the heroes (call it with every snapshot); a building opens (roof up,
  camera-side walls down) while a hero stands in it.
- `setDoors(openCells)`: the snapshot's `map.doors_open` as `[[x, y]]`; the zone's other doors are shut. A named door
  is all the door squares joined to its cell (as `game/content/zones.py door_cells`); any of them opens it. A door
  with `lock` shows a cool light while shut, a `hidden` one shows nothing until open. A door square no name reaches
  always stands open (the server lets figures walk through it). Pure: `doorStates(zone, openCells)` in
  `diorama/door-states.js` -> `[{cells, open, locked, hidden, named}]`.
- `cellAt(px, py) -> [x, y] | null`; `objectAt(px, py) -> {kind, cell, depth, name, id?, set?, model?, piece?,
  squares?} | null` with kind `door | building | rock | set | card | ground` (or what an added picker says); px, py
  are CSS pixels of the canvas; `name` comes from the zone's `objects`, `exits` or `doors`.
- `focus([x, y], ms)`: glide the look point to that square (0: at once; reduced motion makes it a jump).
- `onFrame(fn) -> off`, `addPick(fn) -> off` (fn(px, py) -> `{kind: "figure", id, cell, depth}` or null; depth along
  the camera's forward axis, as `stage.project(...).depth`), `setHover(cell, colour)`, `setPath(cells)` (walk path
  dots), `knock(cells)`, `zone()`, `view()`, `rig` (camera.js rig), `dispose()`.

`stage` (`web/js/board/stage.js`): `{scene, camera, renderer, canvas, onFrame(fn) -> off (fn(t, dt)), project(x, y,
h) -> {x, y, ppu, depth} | null, size() -> {w, h}, view() -> {x, y, yaw, tilt, dist}, aim(view), resize(),
setPost(post), setBackdrop(hex), room, start(), stop(), dispose()}`. World units: 1 = 1 square, x east, z south
(row), y up; a square [x, y] spans x..x+1, z y..y+1.

For figure materials: `import { roomLit } from "web/js/board/diorama/room-light.js"`; `roomLit(material,
stage.room, true)` gives a model the light of the room it stands in (lamps, daylight through doors) and the zone's
`figureFill` (so a hero in the Underburrow is never a black shape).

Draw order (`order.js`): ground 0 (ShaderMaterial, no depth test or write); scenery 1 (houses, rock faces and lids,
melted set pieces, cards with alpha test: opaque, write depth; shadow twins write nothing); marks 4 and the shadow
catcher 3.5 (transparent, depth-tested, no depth write); lamp glows `vfx`. The chasm's hanging faces draw at -0.4
before the ground. Exception: one kit material named "Water" in Thimblewick stays transparent (opacity 0.6, no depth
write), as the model has it.

## Decisions

- One path: no painting/tile fallback, no quality switch, no fog of war, no haze, no table, no see-through dither,
  no sprite ghost, no `depth.js`. The post pass (tilt-shift, grade) is on by default (`opts.post = false` for none).
- The kit is strict: `kit.js missing()` lists every recipe and piece a zone names that the kit lacks; `plan.js`
  throws one error naming them all. Stand-ins (`standins`, usual-recipe pieces) are gone. Sets with no size, set
  entries with no set, models or paintings that fail to load are thrown errors with their names.
- Painted cards are plants only (SPEC 8). A plant is a kit piece with a tag `tree bush flower(s) fern grass hedge bog
  mushroom`. Any other piece the block names (`props`, `at`, `items`, `areas`, `sprinkle`, `trim`, a recipe's `sign`)
  needs a 3D form in `forms.js` FORMS (`{model | set, scale, squash?, shift?, face?: "line" | "open", turn?, out?,
  plant?}`); one with none is a load error naming it. The forms live in board code because the kit is not my package;
  content may move them into the kit (a set named after the piece) later. A planter or a pot is a 3D box with a plant
  card on top: the flowers stay painted, the box is solid. Scales were set by eye.
- 3D forms are `plan.singles` (as tile models); sets they name are loaded after the plan (`index.js prepare`). A
  single may stand at `up` (the rock top); a set's glow rises with it and shrinks with its scale.
- Rock faces show their painting at 42% of the ground's tint (an emissive map): under the torch preset they were
  black bands. A zone's `diorama.bright` now lightens its houses too (the Underburrow's store wall was black).
- `openIds(buildings, cells)` takes hero cells (the board has no units). `cellOf` returns `[x, y]`.
- `plan.js` (new, pure) works out a zone's whole scene in Node; `rooms.js`, `kit-files.js`, `set-files.js`,
  `set-melt.js`, `card-pick.js`, `wall-runs.js`, `inner-walls.js`, `house*.js` are splits of old big files.
  `fogged.js` became `room-light.js` (room light only).
- Review round (three findings, all real): 1. non-plant cards: fixed as above. 2. a door no `doors` entry names
  (the Underburrow office, AT11/AU11) stayed shut and unknown: fixed (it stands open, `door-states.js`); content
  should still name it. 3. the old well, seen from the north, shows the dark lower part of its model in the open
  slot of its U of walls: real, a content fix (below), checked on a scratch copy of the zone.

## Not done

- No speaking ring, x-ray silhouettes, plates or figures (the figures package). No trails, embers, fire glow or the
  "usable thing" light of the old marks. No frame-time step-down: on a slow GPU the post pass costs most
  (`opts.post = false`). The headless screen is software GL: a full-zone frame takes seconds there.
- Set pieces are not frustum-culled per piece (they are melted into a dozen meshes); fine for 56x42 zones.

## For other packages

- Content, please: (1) Thimblewick row 25, column J (J25, `rows[24][9]`): `>` to `#`. That closes the well's ring
  into a 3x3 plinth and hides the model's dark lower part from the north (`recordings/board/well-closed-compare.png`;
  lowering the set to `at [0, 0, 0]` instead sinks the ring into the walls from the south, `well-south-compare.png`).
  J25 is under the well already (blocked, hides), so no walk changes. (2) Underburrow: name the office door AT11 in
  `doors` (the DM, line of sight and `doors_open` only know named doors; the server walks through it shut today).
  (3) A new non-plant piece in a zone needs a form in `web/js/board/diorama/forms.js` (ask the board) or a set.
- Content: the board reads `width, height, rows, legend, doors {cell: {name, lock?, hidden?}}, exits {cell: {to}}`
  (keys only, for rings and names), `objects {cell: {name}}`, `tint`, `diorama {lighting, recipe, buildings, props,
  tiles3d, trim, at, items, models, rock, drop, areas, sprinkle, bright}` and the kit's `grounds[zone].file`.
  `tests/js/board-plan.test.mjs` checks both slice zones against the kit and the files under `art/kit/`.
- `Makefile`: `node --test tests/js/` fails on Node 25 ("Cannot find module"); `node --test tests/js/*.test.mjs`
  works. Not my file: left as it is.
- No change to `game/state/model.py` or `game/content/model.py`.
- `tests/js/cells.test.mjs` (`web/js/ui/cells.js`, the play screen) fails on the exit's `zone`: not my file.
