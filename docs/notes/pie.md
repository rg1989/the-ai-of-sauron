# Notes: the pie model

## What was made

- One paid call: Tripo API v3 text to model (`POST https://openapi.tripo3d.ai/v3/generation/text-to-model`, key
  `TRIPO_API_KEY`), model `v3.1-20260211`, texture on, PBR off, `texture_quality: detailed`, `face_limit: 20000`.
  Prompt: "a small round fruit pie with a golden lattice crust in a shallow tin, storybook game prop, single object,
  plain background". **30 credits, $0.30** (the balance went from 2260 to 2230). The first try was good, so no second
  call. Logged in `docs/spend.md` (the rebuild's running total is $0.30 of $10).
- The result is a red berry pie with a pale lattice and a fluted crust in a grey tin (a deep tin: 0.47 high for 1.0
  across).
- Shrink: the old project's "colour-only 1024 webp meshopt": only the base colour map kept (metal 0, rough 0.85),
  `gltf-transform center --pivot below` (bottom on y=0, middle on the y axis), then `optimize --compress meshopt
  --texture-compress webp --texture-size 1024`. 2.44 MB to 190 KB.
- `pie-gooseberry.glb` is free: the same mesh with its texture recoloured (red filling pixels turned yellow-green;
  crust and tin kept). 199 KB. A tint would have turned the crust and the tin green too.

## Where the files are

- `art/kit/models/made/pie.glb`, `art/kit/models/made/pie-gooseberry.glb`, `art/kit/models/made/README.txt` (who,
  what service, when, prompt, price, recipe). `art/` is git-ignored: these files exist only on this Mac.
- `content/kit/models/made.json` (a catalogue of the new pack, like the CC0 packs; no code reads these catalogues
  today) and `"made"` added to `content/kit/models/index.json`.

## What changed

- `content/catalog/skins.json`: `pie-berry` and `pie-gooseberry` now point at the new models: `length` 0.3, `grip`
  0.5, `rest` "flat", no `lean`, no tint. The skin ids stayed the same (the tests, the state and the fixtures use
  them). `props/Shield_Wooden.gltf` stays in the catalogue: two sets still use it (the `shield-wooden` skin that
  also used it was removed with the starter weapons, docs/weapons.md).
- Sets: `pie-pile` (Underburrow) is now three stacks of new pies (3, 3, 2) standing on the ground, `bright` 1.3;
  `pie-cots` (Thimblewick) has a new pie in each of two cots under its blanket (scale 0.3); `pie-nest` (not placed
  in a built zone yet) has 5 new pies where its shields lay. `iron-pie` is unchanged (still a dark shield).
- **Bug fix in `web/js/board/diorama/set-melt.js`**: melting set pieces wrote each mesh's world matrix into its
  shape, but a meshopt model keeps quantized positions (normalized 16-bit, -1..1), so every vertex was clamped
  to -1..1: the first pie pile was drawn at the board's corner. `worldShape(mesh)` now turns the attributes into
  plain floats first. Test: `tests/js/board-set-melt.test.mjs`. No set used a quantized model before, so nothing else
  changed on screen.
- `docs/contracts.md` 1.6 example skin and `docs/CREDITS.md` ("Made for this game") name the new model.

## Seen on screen (recordings/pie/, git-ignored)

- `nib-1.png`, `nib-side.png`: Nib with a pie in each hand; `gorp-1.png`: Gorp with one; `play-zoom.png`: at play
  distance the lattice still reads as a pie; `drop-behind.png`: a dropped pie lying flat beside Nib;
  `gooseberry.png`: Gorp holding a gooseberry pie and one on the ground; `pile.png`: the pie stacks in the
  Underburrow; `cots-close.png`: the two tucked-in pies in their cots.

## Not done

- The dev fixtures (`web/dev/fixtures/skins.json`) still use the code-built pie; `content-catalog` is what the
  figures page shows by default, and it was checked there.
- The pies are carried at the static `rest: "flat"` spot in front of the hand (the existing figures rule); no
  per-figure grip was tuned.
- Not seen in a full two-seat game; only on the figures and board dev pages.
- The raw Tripo download (2.44 MB GLB, Tripo's render, its text-to-image picture) is kept in `art/kit/raw/made/`.
