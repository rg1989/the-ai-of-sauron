# The kit

The kit is the library of flat paintings that the diorama board is built from (`web/js/board3d/diorama/`).
A new map reuses its pieces. A new piece is painted only when no piece fits.

## Where things are

- `web/kit/index.json` (in git): every piece, in the order of its name, with its type, file, pixel size, tags, price, date and sha256.
- `web/kit/recipes/<id>.json` (in git): how a kind of building is put together from pieces.
- `art/kit/pieces/`, `art/kit/grounds/` (not in git, served at `/art/kit/`): the paintings.
- `art/kit/raw/` (not in git): the paintings as they came, the layout guides, the contact sheet.
- `art/kit-spend.json` (not in git): the spend log. Never edit it by hand.
- `art/kit-backup/` (not in git): zips from `scripts/make_kit.py backup`, meant for a GitHub release.

Look before you paint: `uv run python scripts/make_kit.py list` prints every piece by type with its tags (`list tree` only the ones tagged `tree`), and `sheet` puts them all on one picture.

## Names

A piece is named for what it is, not for where it stands: `<kind>-<variant>`, lower case, with hyphens.
`wall-timber`, `wall-stone`, `roof-slate`, `door-round`, `tree-oak`, `table-cloth`. Not `bakery-wall`.
A one-of-a-kind landmark may be its kind alone: `maypole`, `beehive`, `signpost`.
One painting, one name, one file: `pieces/<name>.png` or `.jpg`. A second look of the same thing gets a new
variant: `tree-pine`, `wall-brick`. A test (`tests/test_kit.py`) holds every name and file to this.

## Types

| Type | What it is | How it is painted |
|---|---|---|
| `wall` | A wall elevation that repeats sideways | Straight-on, fills the frame, made to tile |
| `roof` | A roof surface that repeats both ways | Straight-on, fills the frame, made to tile |
| `gable` | The triangle under a gable roof | On pure green, cut out |
| `door`, `window` | One opening | On pure green, cut out |
| `cutout` | Anything that stands as an upright card: a tree, a table, a maypole | On pure green, cut out |

A cut-out has `tall` (its height in squares), `vary` (how much the height may differ), `jitter` (how far it may
stand from the middle of its square), and may have `tint` and `glow`.

A cut-out bigger than one square has `covers`: `[wide, deep]` in squares (a market stall covers `[2, 2]`). Where
squares side by side hold that piece, it is drawn once for the block and stands in the middle of it, so a market of
six table squares gets two stalls and not six in a pile. Give `covers` to every piece wider than a square.
A piece the map places by hand (`"items"`) clears the squares under its footprint: nothing is scattered on them.
Place one big piece for each thing the first painting shows (one stall to a platform), each a piece of its own.

## Recipes

A recipe names pieces and numbers: the wall piece and height, the roof kind (`gable` or `hip`), piece, pitch,
overhang, slate size (`tile`), tint and the most it rises (`max`), the door and window pieces, and the trim
(`dress`: windows on blank walls, and the house gets trim; `posts`: corner posts; `chimney`; `cap`: the colour of
the flat top of a wall with no roof; `sign`: a cut-out that stands beside the first door).

| Recipe | Walls | Roof | For |
|---|---|---|---|
| `cottage` | `wall-timber`, 1.6 | `roof-slate`, gable | A house |
| `cottage-thatch` | `wall-plaster`, 1.5 | `roof-thatch`, steep gable | A white and red cottage |
| `cottage-stone` | `wall-fieldstone`, 1.5 | `roof-shingle`, gable | A rough stone cottage |
| `cottage-brick` | `wall-brick`, 1.7 | `roof-tile`, gable | A brick and timber cottage |
| `cottage-plank` | `wall-plank`, 1.4 | `roof-thatch`, gable | A blue plank cottage |
| `shop` | `wall-plaster`, 1.7 | `roof-shingle`, gable | A shop with a bay window and a sign |
| `hall` | `wall-timber`, 2.0 | `roof-slate`, hip | A big house |
| `tower` | `wall-stone`, 2.6 | `roof-slate`, steep hip | A tower, also a round one |
| `tent` | `wall-canvas`, 1.4 | `roof-canvas`, low hip | A tent |
| `yard` | `wall-stone`, 0.7, capped | none | A wall round a yard, a well, a ruin |
| `landmark` | none | none | A building that one tall cut-out stands for |
| `shed` | `wall-plank`, 1.3 | `roof-shingle`, low hip | A plank shed: a winch house, a tool store |
| `cellar` | `wall-stone`, 1.3, capped | none | A room with stone walls in a cave: it shows from above |
| `palisade` | `wall-plank`, 1.0, capped | none | A plank partition in a mine, a fence, a hoarding |
| `cave` | `wall-rock`, 0.8 | none | A map's `"rock"` in a cave: cut low so the rooms show |
| `cliff` | `wall-cliff`, 1.6 | none | A map's `"rock"` that rises from open ground |
| `chasm` | `wall-rock`, 3, hanging | none | A map's `"drop"` into the dark |
| `sky` | `wall-cliff`, 3, hanging | none | A map's `"drop"` round a peak; `under`: `sky-clouds`, a sheet of clouds far below that drifts |

A rock recipe's flat top wears the ground painting, so a zone's ground paints the rock's top where the rock
stands. A drop recipe's sides hang under the rim; what lies under the rim is the recipe's `under`, or the dark.

A new kind of building is a new recipe file. It needs no code: a map names it, and the board loads it. Try pieces
that exist first: a brick bakery is `cottage` with another wall piece; a stone barn is `hall` with `wall-stone`.
A piece a recipe names that the kit lacks is stood in for by the same part of the map's usual recipe, so a map
shows before all its pieces are painted.

## A map's block

A map says what it wears in its `"diorama"` block: see `docs/superpowers/specs/2026-11-11-diorama-board-design.md`,
"What a map says". A block may also say:

| Key | What it does |
|---|---|
| `"rock": {"tiles": ["cave-wall"], "recipe": "cave"}` | These tile kinds stand as rock: painted faces under a flat top that wears the ground painting. Recipes `cave` (low, so the rooms show) and `cliff` (tall). The ground's layout guide keeps these squares in their own colour, and the ground paints them as the flat top of the rock. |
| `"drop": {"tiles": ["cliff-edge"], "recipe": "sky"}` | The ground falls away on these tile kinds: cliff sides hang under the rim. Recipe `sky` has a sheet of clouds far below (`under`); recipe `chasm` has the dark. The guide keeps these squares too; the ground paints them one flat colour (black for a chasm, plain sky for a peak), since the board cuts them away. |
| `"areas": [{"box": [x, y, w, h], "props": {...}}]` | Other pieces for a tile kind inside a box: giant mushrooms at the rim of a wood. The first area that names the tile wins; outside every area the block's own `"props"` apply. |
| `"sprinkle": [{"tile", "pieces", "one_in", "touching", "box"}]` | One square in `one_in` of a tile kind gets a piece, where nothing else stands: a crystal on the rim of the rock, a toadstool in the grass. `touching` keeps it to squares next to one of those tile kinds; `box` keeps it inside a box. The pick is hashed from the square, so it is the same every time. |
| `"standins": {"rock-mossy": "barrel-rain"}` | The piece that stands for a cut-out the kit lacks. Without one, the cut-out is left out. |
| `"up"` on an item | How high it stands or floats (a cloud). What stands on rock stands on its top by itself. |

A door of a map with no `"doors"` block stands open: there a door is a plain square.

## Wanted pictures

`web/kit/wanted/<map>.json` lists the pictures a map's block asks for before they are painted: name, kind, size,
aspect, price, prompt text, and for a cut-out its height, spread and `glow`. A wall or a roof may say
`"view": "above"` (a sea of clouds seen from straight above); without it, it is painted straight-on. `"shared"`
names the pieces another map paints. `tests/test_kit_wanted.py` checks names, prices and totals, and that no
picture is wanted twice.

How a wanted list becomes paintings:

1. The paint tool reads every list by itself (`scripts/kit_zones.py`): each picture joins `PICTURES` in
   `scripts/make_kit.py` with its zone, and the kit's style is added to its prompt text. A name that the tool's
   own table has already (`scripts/kit_pictures.py`: Thimblewick and the variety pack) is painted there, once.
2. `plan` shows what is left by zone, with prices and totals; `list` shows the zones' pictures not in the kit yet.
3. A zone's ground is painted from its layout guide with its own prompt (`scripts/kit_grounds.py`): which squares
   keep their own colour (the block's rock and drop, a forest's floor under its trees), what each colour means,
   and everything that must not stand on it. Its style reference is a clean bare ground (Thimblewick's finished
   ground, or the proof of concept's), never a map's old painting. `clean <ground> --from N` uses the zone's own
   clean-up prompt.
4. `build` files each painting into the kit and the index; a cut-out's `glow` goes into the index with it. A
   rebuild refreshes only what it works out (`type`, the file, `px`, `sha256`, `bytes`, `usd`, `made`). Every
   other key of the entry is kept, in its place: one set by hand (`glowColour`, `tint`) and one tuned after a
   look (`tall`, `covers`, `wide`, `tags`) win over the picture's table. `build` names them:
   `built <name>; kept by hand: ...`. So a changed table value (`tall`, `glow`, `tags`, `covers` or `wide` in
   `scripts/kit_pictures.py` or a wanted list) does not reach a piece that is built already: edit its entry in
   `web/kit/index.json`, or delete the key there and rebuild to take the table's value.
5. When a ground is built, the real game shows that zone as a diorama.

- `"props"`: the pieces of each tile. `"tree-*"` is every cut-out whose name starts with `tree-`, so a new tree
  is used without a word. A piece named again is picked more often: `["tree-*", "tree-oak"]`. A square always
  shows the same piece, and each cut-out gets a seeded height, flip and slight tint (`web/js/board3d/diorama/scatter.js`).
- `"trim"`: the house and street dressing of the houses whose recipe has `dress`
  (`web/js/board3d/diorama/trim.js`): `planter` under windows, `lean` against blank walls, and on a tree square at
  the edge of a house's yard a `fence`, a `gate` where a path meets it, or a `yard` piece. Nothing stands on a
  square a figure may stand on, or before a door.
- Name every house in `"buildings"` with its own recipe, so no two neighbours look the same.

## Growing the kit

1. `list` and `sheet`: is there a piece that fits, or a recipe that makes it from pieces that exist?
2. Add the picture to a wanted list (a zone) or to `scripts/kit_pictures.py`. On 2026-11-12 the user removed the
   spending limits for the kit: the caps in `scripts/make_kit.py` are a guard against a runaway loop, raised when
   they are in the way.
3. `plan`, then `paint <name> --yes`, then `build <name>`, then `sheet`, and look. A repaint is
   `paint <name> --yes --again`, once. `build <name> --first` goes back to the first painting.
4. `seal`, commit `web/kit/index.json`, and run `backup` after a batch.

Paid calls run only in a worktree whose `art/` is the link to the main checkout's `art/`: there is one spend log.
Several painters may run the tool at once, in one worktree or in several: the spend log and `web/kit/index.json` are
each changed under a file lock beside them, on the file as it is then, so no painter's line is lost. A paid call claims
its picture first (`raw/<name>.painting`); two painters never paint one picture at once, and the caps count the calls
that run now. `seal`, `backup` and `sheet` are safe beside painters.
Nothing is deleted: a ground that is not used is moved into `raw/` with `set-aside <map>`.

## The model bank

The flat paintings above are one half of the kit; the other half is ready-made 3D models. A structure (a stall, a
cart, a well, a wall) is a 3D model, never a painting. A set (`web/kit/sets/<id>.json`) is how models make one thing:
a stall with its crates and barrels, each part placed in metres (`web/js/board3d/diorama/set-pieces.js`).

- `art/vendor/<pack>/` (not in git): a download as it came, one folder each. Never run anything from it.
- `art/kit/models/<pack>/` (not in git, served at `/art/kit/models/`): the installed models, with their bin files,
  their textures (base colour and normal maps at most 1024 px, other maps at most 512 px) and `License.txt`.
- `web/kit/models/<pack>.json` (in git): the pack's catalogue: title, author, licence, page, and each model's file,
  size `[wide, tall, deep]` and box `min` in the file's units, tags and bytes. Tags added by hand survive a reinstall.
- `web/kit/models/index.json` (in git): the pack ids.

Install a CC0 download: `uv run python scripts/kit_models.py install art/vendor/<pack>/files <pack> --title T
--author A --page URL`. It refuses a pack whose licence text says neither CC0 nor public domain (only CC0 packs are
added without the user's yes). `list [pack] [tag]` prints the models; `list barrel` searches every pack.

Look before you add: `/kit-models.html` shows every model of the bank, with a filter by name or tag and by
pack; click one to see it turning, with its path as a set names it (`props/Stall_Empty.gltf`). Download a new pack only when the bank
lacks a model a scene needs.
