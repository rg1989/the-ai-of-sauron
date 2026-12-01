# Notes: variants of one model (package E, 2026-11-19)

The owner: a few paid models should give many foes, "multiple tiers of the same enemy ... different in maybe
coloring and size". A catalogue entry may now be a variant of another: the same model with its own size, height
and tint, and any weapon in its hand from the act. The first two: the pale dead and the grave brute, both of the
one risen-dead model. No paid call was made.

## What was built

- **The catalogue** (`docs/contracts.md` 1.4): `"of": "<key>"`; a variant gives only `of`, `size`, `tall`, `tint`,
  `looks` (required). `file`, `clips`, `bones`, `front`, `moves`, `hide`, `emotes`, `offsets` are the named
  entry's. Any entry may have `tint` "#rrggbb" (multiplies the model's colours; white changes nothing).
- **The loader**: `game/content/variants.py` `resolve(figures)`, called once in `game/content/load.py` right after
  the catalogues are read (one import and one line, in the other agent's file). A variant becomes a complete entry
  that keeps `of`; one of nothing or of a variant stays as written for the check to name.
- **The page**: it fetches `content/catalog/figures.json` raw (`web/js/ui/board-view.js`, the dev page), so
  `web/js/board/figures/variants.js` `withVariants` resolves it the same way, in `makeFigures` (`index.js`). A
  broken variant carries a `fault` that its model load throws (an error on the board, never a stand-in).
  `models.js`: a variant and its model load the GLB once and share the template, each with its own entry;
  `cloneModel` multiplies the figure's own cloned materials by the tint before it keeps `userData.colour`, so the
  red flash, the hover light and the fade all come back to the tinted colour. The shared template is never tinted.
  The x-ray silhouette is the side's colour, as before. Held props are not tinted.
- **The content check**: `game/content/check_variants.py` (hooked in `game/content/check.py`, one import and one
  line). It reads the catalogue as written (the page loads it so, R7): a variant of nothing, of a variant, with a
  field it may not give, without looks; a tint not `#rrggbb`; and a `looks` that is still the figure tool's
  placeholder, on any entry (the stop the tool's builder asked for).
- **The figure tool**: `tools/figures/variants.py`; the casting sheet's `"variants"` block is checked when it loads
  (`of` a figure of the sheet, `name`, size, tall, tint, no other field, no id that is also a figure's);
  `adopt <world> <variant id>` writes the entry (stops when the model's entry is not adopted yet; figures first in
  one command); `plan` lists "variant of <id>; ...; left: nothing to pay"; `paint`/`model`/`shrink` refuse a variant.
- **Content**: `content/worlds/karnholt-vale/casting.json` `variants` (risen-pale, grave-brute), adopted into
  `content/catalog/figures.json`; the looks of ten figures and the two variants written by eye.
- **Docs**: `docs/contracts.md` 1.4, `content/README.md` (the figures line and one sentence on looks),
  `tools/figures/README.md`, the skill `adding-a-figure` (step 1: variants; step 3: the check stops on the
  placeholder; the lord's blade lesson marked fixed).

## Tests (written before the code)

- `tests/content/test_variants.py` (11): a variant resolves; one that cannot stays as written; the loader resolves
  it; a good variant and a tint on a plain entry are sound; a variant of a variant, of nothing, with a `file`, a bad
  tint, no looks, the placeholder looks are each a problem.
- `tests/tools/figures/test_figures_variants.py` (11): the sheet reads variants; five wrong rows and a clashing id
  stop the sheet; `adopt` writes a variant and keeps written looks; it stops before the model is adopted; `plan`
  lists it with nothing to pay; `paint` refuses it.
- `tests/js/figures-variants.test.mjs` (6): `withVariants`; faults; one file load for a variant and its model, each
  with its own entry; two figures of one model keep two tints and the template stays white; the tint comes back
  after the flash, holds in a fade and under the hover light.

## The checks (real output)

```
nice -n 19 uv run pytest -q tests/content/test_variants.py      11 passed in 0.88s
nice -n 19 uv run pytest -q tests/tools/figures                  53 passed in 0.39s
nice -n 19 uv run pytest -q                                      2526 passed in 53.74s
nice -n 19 node --test --test-concurrency=2 "tests/js/*.test.mjs"   tests 1536, pass 1536, fail 0
uv run python -m game.content check                              The content is sound.
```

Before the looks were written the check said, as it should: `figure karnholt-vale/ilona: its looks is still the
placeholder: look at the model from three sides and write it` (and the same for risen-dead, tobias, abram), `4
problems.` ruff format/check, eslint and prettier are clean on every file changed.

## The tints, chosen by looking

On `/dev/figures.html?cast=karnholt-vale/risen-dead,karnholt-vale/risen-pale,karnholt-vale/grave-brute,
runaway-bestiary/roman` (headless screen on the test machine, port 9404, muted; `tools/devserve.py` on 8837; both stopped
by PID, the SSH forwards and the remote proxy closed afterwards):

- First try: pale `#b8c6d6`, brute `#8c6a4c`. The pale dead came out darker than the plain one (a multiply only
  darkens) and the brute a little rusty red.
- Kept: **risen-pale `#d4e0ee`** (a light cold blue-grey: it darkens little and turns the warm beige-grey of the
  model cool; with `tall` 0.92 he reads as a smaller, colder, bloodless dead man) and **grave-brute `#806a56`** (a
  greyer earth brown: dark with grave dirt, folds of shirt, face and feet still readable; with `tall` 1.3 he towers
  over Roman). Side by side at play zoom the three read as three foes: warm beige, cool grey and small, dark brown
  and huge. None is a flat coloured doll: the texture shows through on each.

Screenshots (`recordings/figures/karnholt-vale/`, git-ignored): `variants-row-v1.png`,
`variants-front-close-v1.png`, `variants-play-zoom-v1.png` (first tints), `variants-front-close-v2.png`,
`variants-play-zoom-v2.png` (kept tints), `brute-greataxe-front.png`, `variants-greataxe-play-zoom.png`
(`&hold=greataxe`), `hit-0-before.png`, `hit-1-flash-180ms.png`, `hit-2-after.png` (a hit on the pale dead: red at
180 ms, its cold tint back after), `xray-behind-box.png` (both variants behind the box as silhouettes). Each figure
from four sides: `looks/<id>-front.png`, `-side.png`, `-otherside.png`, `-back.png` (the first four figures' `-side`
shots were taken with neighbours in the way; their `-otherside` and the single-figure `-side` taken after are the
clear ones).

## The looks written

- ilona: a slim, pale young woman with long light-brown hair in a thick braid over one shoulder, in a white linen
  blouse with full sleeves pushed up to the elbows, a laced dark green bodice, a dark green-grey skirt to just below
  the knee, dark stockings and short brown leather boots
- risen-dead: a gaunt dead man with grey, sunken skin and thin, wild grey hair, barefoot, in a torn, earth-stained
  pale linen shirt that hangs to the hip and ragged dark breeches torn off below the knee
- tobias: a broad, grey-haired man of about sixty with a short grey beard and a stern, lined face, in an open dark
  brown wool coat that ends at the hip, a dark red waistcoat, a heavy iron chain over his chest, grey breeches and
  worn black boots to the calf
- abram: a lean, weathered old man with white stubble and a hard face under a battered, wide-brimmed dark hat, in a
  short brown leather jerkin over a grey shirt with rolled sleeves, a wide belt with pouches and three sharpened
  wooden stakes hanging from it, dark breeches and tall worn boots
- emeric: a thin, hollow-eyed man of about forty-five with untidy dark hair going grey and stubble, in a long black
  cassock with a white neckcloth at the collar, a small wooden cross on a cord on his chest, dark breeches and worn
  black boots
- marta: a small, wiry old woman with a weathered brown face and white hair under a dark headscarf tied at the back,
  in a patched grey wool coat that ends at the hip, a long brown leather apron, fingerless wool mitts, dark trousers
  and heavy muddy boots
- pell: a thin young man with lank, pale blond hair and a nervous half smile, in a shabby brown coat too short for
  him, a ragged grey scarf round his neck, a grubby shirt tied with a cord, patched grey breeches torn below the
  knee, mismatched stockings, one pale and one dark, and worn black shoes
- dorka: a strong, broad-shouldered woman of about thirty-five with warm brown hair pinned up in a bun and flushed
  cheeks, in a cream blouse with sleeves rolled to the elbow, a laced rust-red bodice, a worn cream apron, a long
  dark green-grey skirt to the calf, grey stockings and brown shoes
- sabine: a beautiful, very pale woman of about thirty with long black hair worn loose and dark red lips, in a fitted
  crimson riding coat trimmed with dark braid that ends at the middle of the thigh, white lace at her throat and
  cuffs, a black ribbon choker, black breeches and tall black boots
- luca: a tall young officer with short brown hair and a clean-shaven, earnest face, in a dark blue uniform coat with
  white facings and rows of brass buttons that ends at the hip, a pale cross-belt over one shoulder, pale grey
  breeches and black boots to the knee
- risen-pale: a small, gaunt dead man with cold blue-grey skin and thin, wild hair, barefoot, in a torn grey linen
  shirt that hangs to the hip and ragged dark breeches torn off below the knee
- grave-brute: a huge dead man, far taller than a living one, dark with grave earth from his wild hair to his bare
  feet, gaunt-faced, in a torn, earth-brown linen shirt that hangs to the hip and ragged dark breeches torn off
  below the knee

Left out as too small at play zoom: Ilona's neck ribbon, Abram's scar, Tobias's embroidery, Sabine's ruby. Sides
(left or right) are not named: a Tripo model may be mirrored from its painting (Abram's stakes hang at the hip the
painting did not give them), so "over one shoulder", "hanging from it".

## The lord's blade attack (the lead's `UPPER_ARM` fix)

`?cast=karnholt-vale/lord,runaway-bestiary/roman&hold=longsword`, `figs.play('attack', 'lord', {target: 'roman'})`
(use `blade`), frozen at three moments: `lord-sword-idle.png`, `lord-sword-cut-260ms.png` (the arm raised overhead,
the sword in the closed hand above the head), `lord-sword-cut-400ms.png` (the arm out in front, the blade forward
and down from the hand), `lord-sword-cut-520ms.png` (the follow-through, the sword still in the hand). **The sword
now stays in the hand through the wind-up and the blow.** No board error.

## What still looks wrong or is not done

- The greataxe in the brute's idle hand stands upright with its head beside his face, partly in front of his cheek
  (`brute-greataxe-front.png`); it is the same rest pose Roman has with it. The rest of a big two-handed weapon is
  `weapon-pose.js` / the skin's rest, not this work's files.
- At 400 ms of the lord's cut his body has stepped forward off his base ring (the attack's lunge); the blade's arc
  at 260 ms leaves the frame at that camera. Not a fault of the hand.
- Not played in a real two-seat game: no act uses the variants yet (no `world.json` or act in karnholt-vale, as the
  brief says). The play page goes through the same `makeFigures`, so the tint and resolution are the same there.
- No independent critic has judged the tints and looks yet (R14).

## Decisions taken

- A size, height or tint a variant does not give is its model's (the variant starts as a copy of its model entry
  and its own fields replace the model's); a variant's stray model field is ignored at resolution and named by the
  check.
- The check reads the catalogue file as written (the resolved one cannot show a stray `file`) and does not need a
  new field in `game/content/model.py`.
- A broken variant does not stop the load: the loader leaves it as written, and the check (the one gate) names it;
  the page throws its fault when the figure's model loads.
- The page resolves in `makeFigures`, the one door both the play page and the dev page use; templates are shared per
  model (`files` in `models.js`) and copied per key with their own entry.
- The brute keeps size `medium` (one square) with `tall` 1.3, as the design says; his greataxe is for the act's
  `holds`, not the entry.
- `adopt` writes a variant after the figures of the same command, so `adopt <world> risen-dead grave-brute` works.
