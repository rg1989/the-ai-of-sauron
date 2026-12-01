# Notes: content (data, loader, checker)

## What is built

- `content/worlds/dappled-downs/world.json` (SRD 5.2.1 credits) and `acts/runaway-bestiary.json`: story text,
  11 house rules, 7 public facts, 10 quests (ids, `hidden`), 16 people, cutscenes `great-sneeze`, `grand-pie`,
  `toll-gate`, 11 ready heroes. Zones: thimblewick, underburrow built; glimmerwood, snoozeberry-peak `built: false`.
- `zones/thimblewick.json`, `zones/underburrow.json`: old map format; contract exits; no `fog`; no enemy spawns;
  new `about`, `places`, and `objects[cell].finds` ([{use, text, fact?, leads?}], the old finds).
- `catalog/`: figures (32: people, kinds, heroes), kinds (6), items (23), skins (14), voices (29).
- `heroes/<id>.json`: 11 frozen level-1 sheets, numbers from the old builder run read-only.
- Kit fixes: `well` blocks and hides; `lectern` says it is empty (BookStand.gltf has no book: rendered to check).
- Code (game/content/): `load.py`, `zones.py`, `setpieces.py`, `glb.py`, `check.py`, `check_kit.py`,
  `check_refs.py`, `check_voices.py`, `check_board.py`, `check_words.py`, `check_items.py`. Tests:
  `tests/content/` (111 tests, fixture tree in `conftest.py` + `tree.json`). `docs/CREDITS.md`, `content/README.md`.

## Interfaces

```python
from game.content.load import load, ContentError
load(root, world=None) -> Content          # root = content/; world defaults to the first world folder
from game.content.check import check
check(content, art_root, voices_file=None) -> list[str]   # art_root holds art/ and data/; [] = all good
from game.content.setpieces import squares_of, cells_under, footprint_of, load_sets, set_ids, METRE, EDGE
squares_of(models, sets, width, height) -> Squares(blocked, hides, under)   # frozensets of (x, y)
from game.content.check_board import reach    # reach(zone, starts) -> set of squares a walk gets to (4-way)
from game.content.check_voices import speakers, kokoro_ids
from game.content.check_words import PROPS, props_in, shown_in   # prop words; shown_in(content, zone) -> set
from game.content.glb import model_json, roles, node_names
```

Loaded shapes worth knowing:
- Cells become squares in: `Person.cell`; `Person.flees` = `{"when", "to": (x,y), "exit": (x,y), "then":
  {"zone", "cell": (x,y)}}`; `Cutscene.stage` = `({"who", "cell": (x,y)},)`, `Cutscene.after` = `({"who", "walk":
  (x,y)},)`; `Zone.exits`/`objects` keys; `Zone.places[i]["at"]`. Door `kept_by` lists person ids (in the file).
- `Person.stats` = the kind's stats with the person's own on top; `Person.looks` = the figure's unless overridden.
- `Zone.blocked`, `Zone.hides`, `Zone.under_sets` are filled from the sets (the well: J25 J26 J27 in all three).

## Additions to the shared model (game/content/model.py)

- `Zone.about: str = ""`, `Zone.places: tuple[dict, ...] = ()` (named parts of a zone, for the DM prompt).
- `Person.stock: tuple[str, ...] = ()` (items a person can hand out; docs/integration.md asked for it). Maple's
  stock is `["gooseberry-pie"]` (the Grand Pie), the Mayor's `["shiny-button"]`. No other model change.

## Ids

People: folio, professor, mayor, granny, maple, nib, gorp, grand-pie, sprocket (thimblewick); gilda, snikk,
fizzwick, nubbin, wobbler, crumpet, huffington (underburrow). Groups: pie-thieves, toll-company, own id otherwise.
Heroes: roman, nina, dottie-ironmuffin, tansy-tumbletoe, ozzie-puddlegum, sister-marigold-sunbeam,
krug-fernhollow, vex-brimbuckle, rue-cinderwhistle, pyrrick-kettlescale, nettle-quickpocket (voice id = hero id).
Items: pie, gooseberry-pie, shiny-button, bottle-cap-crown, lift-crank, quarterstaff, dagger, shortsword, longsword, greatsword, scimitar, mace,
flail, spear, javelin, shortbow, longbow, leather-armor, studded-leather-armor, chain-shirt, chain-mail, shield.
`use` values (check_refs.USES): staff blade dagger axe bow thrown spell claws bite slam food shield armor trinket.
Skins: `model` (art/kit/models/) or `build`: "staff" (`"crystal": false` = a plain spear), "bow", or "none" (armour:
the figure's own model shows it; the item's `shows` words must be in the looks); plus tint, lean, length, grip, rest
(up|forward|side|flat), hand (right|left). Quests: the glitter gambit is now `pie-gambit`.
Hero sheet keys: id name species race class background level xp size abilities prof hp ac speed (squares) init
saves skills expertise checks ("<skill>", "<ability>", "<ability> save") attacks holds wears ("body", only when the
model shows it) armor (the body armour that sets the AC, seen or not) inventory (all gear; the pack is inventory
minus holds, wears and armor)
feats features resist darkvision (squares) languages model voice looks tall gender age backstory.

## Decisions (and why)

- **The Professor keeps his hat.** The task said his hat blew away; his model (made from
  art/standees/runaway-bestiary/professor-barnaby-quillfeather.png) wears a tall blue hat, so saying it is gone
  would be a promise the board breaks. No pigeon anywhere; the hat-cage object now holds "one grey feather".
- **Maple's rolling pin rests on her shoulder, in her hand.** The pose text said "tucked in her apron", but her
  static model was made from a standee that holds it on her shoulder. Looks follow the model.
- **Sprocket sits beside the bell frame (AO16)**, not in it: the frame blocks its squares, and a figure cannot
  stand on a blocked square. It is not posted, so `join_party` can take it.
- **Both pie thieves have the flee rule** (to J24, exit J26, then underburrow G9): whichever is left alone flees.
  J24 is 2 squares from J26 (the well covers J25-J27); docs/integration.md lets a hero use an exit from 2 squares.
- Chests are not in the slice: no `$` tile is left in either zone (see review fix 5).
- Dropped from the house rules: Folio's healing page, quest stamping, pets, Folio's bookmark gift, levels, boss
  numbers of zones not built, the invention licence. No action exists for them yet.
- Kobold traits: only "pack tactics" (code does it). Sunlight sensitivity is not coded, so not promised.
- Sacred flame and vicious mockery stay spell attacks with `to_hit` (as the old game), not saves. The Alert feat
  adds the proficiency bonus to initiative (SRD 5.2.1): Tansy and Nettle have init +5.
- Hero `wears` lists body armour only, and only when the model shows it (skin "none"; Dottie, Krug, Nettle, Rue,
  Tansy). Nina (gown), Vex (coat) and Marigold (robe) have `armor` and `wears: {}`. `holds`: the main weapon (right),
  a shield (left).
- Voices: no two speakers who can meet in one zone share a base voice; the narrator, Folio, all 11 heroes, Nib,
  Gorp and a spawned kobold count everywhere. Zone-only people may reuse a voice across zones (Maple/Nubbin
  bf_lily, Grand Pie/Wobbler am_fenrir, Professor/Huffington bm_lewis). Not auditioned by ear yet.
- `light` is kept (the shared Zone has it); `fog` is gone. The ground painting is `art/kit/grounds/<zone>.jpg`.
- Reachability is a 4-way walk from the hero spawns; an object under a long set counts as reached from beside the
  set (the old well).

## Review fixes (all 7 findings were real)

1. Nib's looks: goggles from two bottle bottoms, a big shiny button, a fork and a spoon (seen on the 3D model).
2. Gorp `hide`: one capsule, measured by decoding the meshopt mesh and the texture (crust and tin above the
   fingertips, radius 0.2). Checked on the figures page: after `drop` his right hand is empty; a thin tin base stays
   as the palm (cutting lower opens a hole into the hand).
3. check_words works per zone: a zone's texts and its cutscenes may name what that zone shows (its people, the
   companion, their stock, its sets); the opening the start zone; the rest any built zone. Hero gear and figures
   nobody placed no longer count. Who in a sentence holds the prop is left to game/dm/lint.py.
4. Cutscene `after` names are checked; no two stage (or after) figures share a square, nor take someone's square.
5. No chests: the 11 `$` tiles are floor, deck or crates (the FUN and DOOM boxes are crates, `finds` say they hold
   only notes); legend and tiles3d drop `chest`. Fizzwick's trap, the sparkle in the pool, the clinks and the trunk
   are gone. check_items refuses a chest tile; `trunk`, `glitter`, `lucky rock`, `spoon`, `mop`, `apple` are PROPS.
6. Things the story asks for can be had: the Mayor stocks shiny buttons (Nib, the toll, Sprocket, Crumpet); the
   Wobbler holds the crown and the crank (a catch drops them); the glitter bomb is a squashed pie; no lucky rock, no
   spoon to give, no honey or scarf reward. No object use takes a thing (check_items refuses take, borrow, pry...).
7. On-model armour must be in the looks (`shows` words on armour items); see the hero decision above.
- Also (docs/integration.md section 9, asked by tests/dm/test_turn_spells.py): Roman has magic missile (`roll`
  auto, 3d4+3, range 24, `uses` 2) and fire bolt (`roll` attack); Nina has healing word (heal, 2d4+3, 12, 2 uses).

## Not done

- The Wobbler's mesh shows the crown and crank inside it, and it now holds them as props too: on a static model the
  board puts props at fixed offsets, so they show twice until it is caught. A `hide` for the mesh ones is not made.
- Not seen on the board after the zone edits (the browser pane was hidden and no headless screen was free); the
  tile plan was run in node instead: no chest models, X6 and R35 are wooden crates.
- `game/content/heroes.py` was not written: the sheets are frozen JSON; no rebuild-and-compare test.
- Cutscenes outside the two zones (marmalades-taunt, hat-pigeon...) and the Glimmerwood and Peak people are not
  ported. `content/kit/README.md` is still the old painted-kit guide.
