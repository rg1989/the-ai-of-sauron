---
name: dressing-a-zone
description: Use when you build or change a zone's map or its 3D dress, or when the owner or a critic says a place looks wrong.
---

# Dressing a zone

Change data, not board code, when you can. Build only what the zone's painting shows, one object per painted thing,
and nothing it does not show. Everything a player can use is 3D and lights from within (LESSONS O13). Read
`content/README.md` "Writing a zone"; `content/kit/README.md` is the old kit's guide (its painting and paid-art
parts do not apply).

## The parts

- **Map** `content/worlds/<world>/zones/<zone>.json` (`docs/contracts.md` 1.3): `rows` (one string a row) and
  `legend` (char to tile; the tile names are those in `BLOCKING`, `ROUGH` and `SIGHT_BLOCKING` of
  `game/content/model.py`; a name in none of them can be walked and seen through), `light` (sight radius in
  squares), `about`, `places`, `doors {cell: {name, lock?, home?, kept_by?}}`, `exits {cell: {to, zone, arrive}}`
  or `"closed": "<why>"`, `objects {cell: {name, uses, finds}}`, `spawns.hero`. Cells are names (`J26`, from 1);
  `at` in the dress is `[x, y]` in squares from 0.
- **Dress** (`diorama`): `lighting` (`sky`, or a preset of `web/js/board/diorama/presets.js`: day, dusk, night,
  overcast, torch; or the zone's own values over one: `{"preset": "dusk", "sun": {...}, "sky": {...}, "haze": ...}`,
  `docs/contracts.md` 1.3), `recipe` and `buildings` (recipes in `content/kit/recipes/`), `props`, `tiles3d`,
  `models` (`{set, at, turn, scale, tint}`), `rock`, `drop`, `bright`, `camera` (`{"yaw": 45}`: the opening view
  turned so the heroes come in from the side the story says; a compass shows north).
- **Tints** (`"#rrggbb"`, multiplying a piece's own colours): a recipe's `walls.tint`, `roof.tint`, `roof.gableTint`,
  `doorTint`, `windowTint`; a `tiles3d` choice's, run's or run top's `tint`; a `models` entry's `tint`. A multiply
  only darkens and can only take colour out with its opposite: a blue shutter goes grey under a warm brown tint
  (`#9a7a5a`), an ochre gable under a cold blue one (`#6a7a9a`), an orange table under `#5a6070`. Tint a shared set
  through the zone's entry, never in the set's file. A lamp post's iron glows as brass in its own lantern's light:
  its set part says `"lampLight": 0.03` (docs/notes/last-look.md).
- **Light at night**: a set with `glows` (an iron lamp, candles, a crystal) lights the squares within its
  `light_reach` (3 by default) while the zone's lamps burn (dusk, night, torch, or `lighting.lamps` >= 0.5); a hero
  sees a lit square up to twice the zone's `light` away, in a clear line (game/rules/sight.py lit_seen). Put lamps
  where people live. A building in sight is drawn whole; a band of four squares past sight shows the ground dim.
- **Sets** `content/kit/sets/<id>.json`: `about` (the DM reads it), `size` `[wide, deep]` in metres, `blocks`
  (default true), `hides` (taller than a hero's eyes), `parts` (kit `model`s from `content/kit/models/*.json`, or
  shapes with a `paint`). A set blocks its squares unless it says `"blocks": false`; a figure never stands inside
  a set that looks solid (O15: two heroes under the well's roof).
- **Walls**: one rule for every building (`docs/notes/board-polish.md`): a wall square holds a slab 0.34 squares
  thick. Never thicken a wall by adding squares.
- **Ground**: the painting named in `content/kit/index.json` `grounds.<zone>.file` (`art/kit/grounds/`). A new zone's
  ground is a card `ground-<zone>` of the world's `pictures.json`, painted with `uv run python -m tools.pictures
  paint <world> ground-<zone> --yes "<the owner's words>" --cap '$0.10'`: it writes the file and its index entry
  (real px, sha256, bytes, usd, made); painted again (`--again`, new words) it gets a new name, `<zone>-r<n>.jpg`.
- **Past the edge** (no data needed: `web/js/board/diorama/beyond-plants.js`, `road-glow.js`): the ground painting
  runs on, mirrored (or plain with `"beyond": "plain"`); the zone's own plants run on there, open grass grows into
  wood within three squares when its `props` has a `tree` list; roads, water and rock stay open; it all melts into
  the preset's haze, so no line shows where the map ends. A way out on the map's edge that no shaft stands over gets
  a door of warm light three squares up its road, faint at rest and welling up when hovered: put a road's exit
  squares on the road itself. A zone whose edge should be wooded names a `tree` list in `props`.
- **Music**: `"music": {"place": "village", "explore": "grim", "danger": "dread", "fight": "combat"}` names a folder
  of `music/<place>/` for each state of play (a state it leaves out falls back: boss, fight, danger, explore); a
  named place indoors (the inn) may say its own `"music"`, heard while a hero is inside its roofed building
  (`content/README.md` "Music"). The check names a folder without a track that the world's music sheet does not plan.
- **Ambience**: `"ambience": "winter-wind"` on the zone names its loop (`music/ambience/winter-wind/`); a place indoors
  may say its own (`"ambience": "hearth"`). Indoors the zone's loop is hushed and muffled. A name with no loop is
  silent. Every folder a zone names is a track of `content/worlds/<world>/music.json`: run `uv run python -m
  tools.music plan <world>` after any change (it lists each state of each zone and place, and what is left to make).

## Steps

1. Start a new zone with `uv run python -m game.content new zone <id>`; edit an old one with exact text edits.
2. Lay rows and legend from the painting square by square; doors on outer walls; exits both ways.
3. Place sets with `models`; reuse a set or a kit model before making one (skill `adopting-free-asset-packs`).
4. When a geometry rule changes (walls, a set's footprint), repaint the ground by script, never by hand (R13):
   ```
   python3 art/kit/grounds/thimblewick-repaint-r3.py <before.jpg> <out.jpg> [preview_dir]
   python3 art/kit/grounds/thimblewick-cobbles-r5.py <in.jpg> <out.jpg> [preview_dir]
   ```
   Keep the original, give the output a new name (`thimblewick-r7.jpg`), point `grounds.<zone>.file` at it.
   These scripts live in git-ignored `art/` and are made for Thimblewick; a new zone gets its own script there.
5. Check, then look:
   ```
   uv run python -m game.content check        # walls, exits, reach, sets, paintings
   uv run pytest -q tests/content tests/rules
   node --test tests/js/board-*.test.mjs
   ```
   Open `web/dev/board.html?zone=<id>&world=<world>` (skill `checking-the-board-on-screen`) with `open=`, `doors=`, `hover=`,
   `fog=`, from four sides, close and at play distance, by day and with its lights.
6. Give the shots to an independent critic (R14); fix and look again until the list is done.
7. Walk it in the real game on two seats: paths, doors, hover names, who is hidden indoors.

## Good looks like

The check is sound; every person, object and exit can be walked up to; no ground apron or seam round a building;
lights are small sources that light what is round them in their own colour, never a pale disc over the picture;
the fog is dark where never seen, dim where known; hovering a door, way out, object or figure lights it and names it;
no line where the map ends, from any side: the land runs on and melts into the haze, and the trees past the edge on
the camera's side step out of its way.

## Mistakes already made

- R5: `git checkout` on a zone file threw away two rounds of edits. Copy the file aside to back out.
- R7: the check said sound while the board could not load a set. Today the check looks for
  `art/kit/grounds/<zone>.jpg` while the board loads `grounds.<zone>.file`: keep both present until the check reads
  the index.
- R13: ground painted for thick walls showed stone aprons; a remote browser kept the old file.
- R14: 21 visible problems after "done". The owner: "a lot of things are very, very unpolished and visibly so".
- R25 (a hero stood with her head inside the well shaft's collar: look at a figure on every free square beside a set).
- R54: a way out's light was blocky, then rose from a line at the map's edge; shadows stopped in a line there. Look at
  each edge from the camera's side too, and at a road's exit with the pointer on it.
