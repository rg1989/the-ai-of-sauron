---
name: adding-a-figure
description: Use when a person, creature or hero needs a new or changed 3D model, a held prop or a voice, or when a figure looks, faces or sizes wrong.
---

# Adding a figure

A figure is always its own 3D model: no card, portrait body, medal or stand-in, ever (CLAUDE.md rule 2, LESSONS
O11). A missing model is an error when the content loads. What the words say a figure carries, it must carry (O2).

## Steps

1. **Find a model.** In this order (O34): one already in `art/models/` (`content/catalog/figures.json` lists them),
   or a **variant** of one (below),
   a free CC0 pack (skill `adopting-free-asset-packs`), and last a paid generation with the figure tool,
   `python -m tools.figures` (`tools/figures/README.md`). Never by hand or with a one-off script (`CLAUDE.md`, "The
   campaign engine"). Never hand-repair a mesh; replace it (R12).
   - Name the figure in the world's casting sheet, `content/worlds/<world>/casting.json`: the world's one `style`
     and rig-ready `pose` texts, and per figure `name`, `look` (what the painting shows: legs and arms clear, no
     long skirt or cape, hands empty), `rig` (`biped` or `quadruped`), `clips` (a biped: `idle`, `walk`, `slash`,
     `hurt`, `fall`; a quadruped: `walk`), `size`, `tall`. People who never fight get `idle` and `walk`.
     A figure that is not a person (the wolf) gives its own `style` and `pose` texts, in place of the sheet's: a
     wolf is not painted as "a realistic adult human" in an A-pose.
   - `uv run python -m tools.figures plan <world>` (free) shows each figure's steps and what the rest costs.
   - Paid steps only with the owner's yes for that run, a plan with the price first, inside a cap (O33, R12, R49).
     The tool refuses without `--yes "<his words>"` and `--cap`, writes its line into `docs/spend.md` before each
     call and the real after it, stops before a call over the cap, and tries a failed step again only with
     `--again` and new words:
     `uv run python -m tools.figures paint <world> <id...> --yes "<words>" --cap '$0.20' --job "<job>"` (Gemini, about
     $0.06 a picture), then `uv run python -m tools.figures sheet <world>` (the paintings side by side in
     `recordings/figures/<world>/sheet.html`) for the owner's approval, then
     `uv run python -m tools.figures model <world> <id...> --yes "<words>" --cap 95 --job "<job>"` (Tripo: model 40,
     rig check free, rig 25, 10 a clip). A rig check that refuses spends nothing more: paint that figure again once
     (`paint ... --again`); a second refusal goes to the owner.
   - Weapons fused to the body were the pain of the last round: the pose text keeps the hands empty and a figure
     carries its things as props (step 4).
2. **The file.** `uv run python -m tools.figures shrink <world> <id...>` (free): the raw
   `art/kit/raw/<world>/<id>.rigged.glb` to `art/models/<world>/<id>.rigged.glb`, only the base colour map, then
   `gltf-transform optimize` (meshopt, 1024 WebP) with nothing that breaks a skin; it fails when a bone or clip is
   lost. It runs
   `npx --yes @gltf-transform/cli@4.5.1` (not a project dependency). A rigged file needs no `center`: the board
   stands a model on its feet and hips. A static file from a pack is shrunk as `docs/notes/pie.md` lines 12-14 did
   (`center --pivot below` first). `art/` is git-ignored: say where the files live.
2b. **The face** for the turn strip: `uv run python -m tools.figures face <world> <id...>` (free, ffmpeg) cuts the
   head and shoulders of each painting into `art/faces/<world>/<id>.jpg`, 256 px, where the page asks
   (`/art/faces/<model>.jpg`). The default box fits a front-on painting; a figure painted otherwise (the wolf, from
   the side) gives its own `"face": [x, y, w, h]` in fractions in the casting sheet. A variant takes its model's.
   Without a face the turn strip shows an empty grey disc.
3. **The catalogue entry** in `content/catalog/figures.json` (shape in `docs/contracts.md` 1.4). For a made figure:
   `uv run python -m tools.figures adopt <world> <id...>` (free) writes `"<world>/<id>"` from the shrunk file and the
   sheet, and touches no other entry. Then set by eye what it cannot know:
   - `file`, `front` (degrees that make it face south at rest; 270 for Tripo's figures, set by eye), `size` (tiny,
     small, medium, large), `tall` (its height beside others of its size: 1.0 is the size's usual height), `moves`
     (`walk`, or `fly` for a hovering one).
   - Rigged: `clips` lists only the roles the file really has (`idle`, `walk`, `attack`, `hit`, `fall`; Tripo's
     `slash` is the attack); `bones` names the nodes for `right`, `left`, `head`, `back` (a Mixamo skeleton:
     `mixamorig:RightHand`, `LeftHand`, `Head`, `Spine2`). Static: `"clips": []`, `"bones": {}`; it moves like a
     figurine and carries props at fixed offsets (`"offsets": {"right": [x, y, z]}` in figure heights).
   - `hide`: capsules that cut a prop baked into the mesh (Gorp's palm pie), each with a `what`.
   - `emotes` (optional): emote clip files (Roman and Nina have `*.emotes-<n>.glb`).
   - `looks`: written by looking at the model from three sides, naming only what it shows (Nib's goggles, Gorp's
     basket of pies). What changes hands is not in `looks`. `adopt` writes "LOOK AT THE MODEL AND WRITE THIS" in a
     new entry and never overwrites written looks; `plan` shows "looks to write" and the content check stops on
     the placeholder until a person has looked.
   - **A variant** (the owner, 2026-11-19: a juvenile and an adult bear, a pale dead and a grave brute): a common
     foe's tiers are one model with its own `size`, `tall` and `tint` ("#rrggbb", multiplies the model's colours;
     props are not tinted), and its own weapon in the act's `holds`. Write it in the casting sheet's `variants`
     (`{"<id>": {"of": "<figure id>", "name": ..., "tall": 1.3, "tint": "#806a56"}}`), then
     `uv run python -m tools.figures adopt <world> <variant id>` (free) writes `{"of": "<world>/<id>", ...}`. A variant
     gives only `of`, `size`, `tall`, `tint` and its own `looks`; a variant of a variant is refused
     (`docs/contracts.md` 1.4). Choose the tint by eye: the model and its variants side by side at play zoom
     (`?cast=<model>,<variant>,<variant>,runaway-bestiary/roman`) must read as different foes, and none a flat
     coloured doll. A multiply only darkens: a pale tier is a light cold tint (#d4e0ee), a dark one a mid tone.
4. **What it carries.** A held thing is an item (`content/catalog/items.json`, `use` picks the move) with a skin
   (`skins.json`: a kit `model` or a `build`). The person's `holds` and `wears` in the act name them; `stock` is what
   they can hand out.
   A thing no kit has (an ash stake, a hand mirror) is made from words, never by a one-off script: name it in the
   casting sheet's `"props": {"<id>": {"name": "ash stake", "prompt": "<one object>, single object, plain
   background", "length": 0.3}}`, see its price with `plan`, then with the owner's words
   `uv run python -m tools.figures prop <world> <id...> --yes "<words>" --cap 60 --job "<job>"` (Tripo v3
   text-to-model, 30 credits a prop, one try; the same spend lines and `--again` rule). It saves
   `art/kit/raw/<world>/<id>.model.glb`, shrinks it as the pie was (base colour only, `center --pivot below`,
   meshopt, WebP 1024) into `art/kit/models/made/<id>.glb`, and prints the `skins.json` and `items.json` entries:
   write them by hand, then set `grip`, `rest` and `turn` by eye on `web/dev/weapons.html` (the tool writes neither).
5. **A kind** (a creature the DM may spawn): `content/catalog/kinds.json` with `model`, `stats`, `voice`,
   `spawnable`. SRD numbers; a change gets a line in `docs/CREDITS.md` "Changes".
6. **The voice**: an entry in `content/catalog/voices.json` (`kokoro`: `voice`, `lang`, `speed`). No two speakers
   who can meet in one zone share a base voice. Make an audition clip (never played):
   `uv run python -m tools.voice_check --only <id>` (writes `recordings/voices/<id>.wav`); the owner chooses by ear.
7. **Check**: `uv run python -m game.content check` (file, clips and bones are read from the GLB) and
   `uv run pytest -q tests/content`.
8. **Put it on the dev page.** `web/dev/figures.html?cast=<catalogue key>,<key>` shows those figures in a row in
   place of the fixed cast (the name is the key's last part, side neutral, hands empty); `&hold=<item>` puts that
   item in every right hand. For example
   `/dev/figures.html?cast=karnholt-vale/lord,runaway-bestiary/roman&hold=longsword` stands the lord beside Roman,
   both with a longsword. `figs.view('lord')` looks at one close up. A key the catalogue lacks is an error.
9. **Look** on `web/dev/figures.html` (skill `checking-the-board-on-screen`): from the front, side and back
   (`figs.view('<id>')`, `figs.view('behind')`), behind the box (its silhouette), and play every cue:
   `figs.play('attack', '<id>', {target: 'roman', use: 'claws'})`, `hit`, `drop`, `burst`, `flee`, `emote`.
   Stop a moment with `figs.freeze(300)` for a shot. Then see it at play distance in the real game:
   `dm.look([x, y], yaw, tilt)` round its square and `dm.pointFigure('<id>')` for its hover. If it plays a part
   in play, run a two-seat game too (skill `playing-two-screens`).

A new model is not in git. Tell the owner that the release archive is due (`uv run python -m tools.assets pack`,
skill `writing-world-content` step 10), or a public clone cannot start.

## Good looks like

No error in `figs.board.errors()` (in the game, `dm.errors()`); the figure stands centred on its base ring in its
idle pose, faces south at rest, is the right size beside Roman; props ride the hand bones in every clip and drop on
a hit; `looks` matches what you see and nothing in it is too small to read at play zoom.

## Mistakes already made

- O11, O12: the old figures fell back to flat pictures. There is no fallback to add.
- O14: measured in the T-pose and not centred on the hips.
- O2 and the critic's render: Nib's model wears goggles while the text said nobody wears glasses. Look first.
- The Wobbler's mesh shows his crown and crank and he also holds them as props: they show twice (no `hide` yet).
- R12: do not fix a mesh by hand. R17: a cursor on a figure is read from `canvas.style.cursor`.
- The lord (2026-11-19, the first figure of the tool): on a Mixamo skeleton a blade's cut moved the sword out of
  the hand, because `web/js/board/figures/weapon-pose.js` finds the arm by `/upper_?arm/` and Mixamo calls it
  `mixamorig:RightArm`. Play a blade's attack, not only the idle, before calling a new skeleton done. (Fixed the
  same day: `UPPER_ARM` in `weapon-moves.js` takes Mixamo's arm; the lord's cut keeps the sword in his hand.)
