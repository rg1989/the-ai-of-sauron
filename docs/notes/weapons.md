# Notes: the starter weapons (docs/weapons.md sections 1 and 2)

## What was made

- 17 Tripo models, one a skin of the design's table, in `art/kit/models/made/<skin>.glb` (git-ignored: on this Mac
  only). Each one's task, look, size and skin numbers: `art/kit/models/made/README.txt`. The catalogue of the pack:
  `content/kit/models/made.json`. Credits: `docs/CREDITS.md`.
- Paid: 23 tries, 690 credits, **$6.90 of the $7.00 cap** (balance 2230 to 1540), every line in `docs/spend.md`.
  The cap is reached: no more calls for this job.
- Second tries (one better prompt each; the first was refused): `dagger-bard` (try 1 was a stiletto shoe),
  `flail-fighter` (a spiked ball on a stub, no chain), `javelin-light` (a purple tube with no point),
  `shortbow-rogue` (two arrows and a loose limb fused in), `longbow-ranger` (drawn string, a fused cross stick),
  `staff-wizard` (a club as thick as an arm; the second is slender).
- Raw downloads, Tripo's render and its text-to-image picture of every try: `art/kit/raw/made/<skin>.raw.glb`,
  `<skin>-try2.raw.glb`, `*.render.webp`, `*.generated.jpeg`. The refused first staff, shrunk, is not kept.
- Shrink (the pie's recipe): base colour only, metalness 0, roughness 0.85 (a 10-line script on
  `@gltf-transform/core` from the npx cache: `~/.npm/_npx/<hash>/node_modules/@gltf-transform/core/dist/index.js`,
  `NodeIO`), then `npx --yes @gltf-transform/cli center --pivot below` and `optimize --compress meshopt
--texture-compress webp --texture-size 1024`. 2.2-3.8 MB to 160-270 KB each.

## The code

- `designs.js`: a skin may carry `"turn": [x, y, z]` (degrees about the fixed x, then y, then z, before `lean`);
  `designOf` gives it in radians, `[0, 0, 0]` when absent, and refuses anything that is not three numbers.
  `game/content/check_items.py` refuses such a skin too. Tests: `tests/js/figures-designs.test.mjs`,
  `tests/content/test_check_skins.py`.
- `props.js`: `normalised` turns (three Euler order "ZYX" = fixed x, y, z), then leans, then stands the model.
  **New**: the hand's line no longer runs through the middle of the model's lowest fifth but through the median of
  its points at the grip's height (falls back to the lowest fifth when no point lies there, as with the built
  staff whose cylinder has points only at its ends). A bow is now held by its handle, not between its limb and
  its string. `keyOf` includes the turn. `normalised` and `keyOf` are exported for `tests/js/figures-props.test.mjs`.
- Server: the item `spear` has the use `spear`; a javelin used in melee is `spear` (was `staff`): `game/rules/
weapons.py` `_reach`. `spear` is in `game/content/check_refs.py` `USES`. New items `greataxe` (1d12 slashing,
  heavy, two-handed, cleave: shows "(not in play yet)") and `handaxe` (1d6 slashing, light, thrown 4/12, vex), both
  use `axe`, icon `it-axe`. Tests: `tests/rules/test_weapons.py`.
- The hero's own skin: `nina`, `rue-cinderwhistle` carry `{"item": "dagger", "skin": "dagger-bard"}` (holds and the
  inventory's two daggers); `sister-marigold-sunbeam` `{"item": "shield", "skin": "shield-cleric"}`. The server
  already kept a skin through equip, stow, drop, pick up, give, a throw and the snapshot: no server change was
  needed. Tests that say so: `tests/rules/test_hero_skins.py`.
- Old skins removed: `blade-bronze`, `greatsword-bronze`, `shield-wooden`, `bow-wood`, `spear-wood`; in the
  regeneration also `staff-crystal`, `dagger-bronze`, `mace-bronze` (`tools/mock/cast.py` now names `staff-wizard`,
  `dagger-bard`, `mace-cleric`).
- `content/catalog/figures.json`: `sister-marigold-sunbeam` got `"offsets"`: the mace rides in her raised right
  hand (`[-0.26, 0.72, 0.08]`), the shield at her left side outside the bread basket (`[0.28, 0.4, 0.05]`).

## How a turn was found (scratch tools, not in the repo)

- A raw Tripo GLB is uncompressed: positions, UVs and a JPEG texture read with numpy in a few lines. Principal axes
  of the points: the longest to +Y, the next (the blade's width, the bow's curve) to +X, the thinnest to +Z; the
  rotation written as degrees in three's "ZYX" order; a picture of the turned points from the front and the side
  with tenths marked, to choose `flip` (handle down), the width's sign, and to read the grip height. For a shield:
  its thinnest axis to Z, its up kept; for a flail, a mace, the handaxe, the handle's direction given by hand.
- Then on the page, by eye. `grip` is from the bottom, `length` a part of the figure's height.

## The page

`web/dev/weapons.html` (helpers `web/dev/weapons-cast.js`, `web/dev/weapons-rack.js`, test
`tests/js/weapons-cast.test.mjs`): the 11 ready heroes five squares apart, each with its own holds, and a rack of
every made weapon skin with its name. `?hero=<id>&item=<id>&skin=<id>` shows one hero holding one thing.
`window.weapons`: `ready`, `hold(hero, item, skin?)`, `reset()`, `view('row')`, `view('rack', skin?)`,
`view(hero, 'front' | 'right' | 'left' | 'behind' | 'play')`, `kit(hero)`, `errors()`.

## Seen on screen (recordings/weapons/models/, git-ignored)

- `<hero>-<skin>-front|right|left|behind.png` for every hero and every weapon of its kit (the kits of all 11, plus
  the greataxe and handaxe on Krug and Dottie); `<hero>-play.png` each hero at play distance; `rack.png`,
  `rack-wide.png`, `rack-close-1..9.png`, `rack-shield-paladin.png`; `row.png`.

## Still not right

- `mace-cleric` (kept first try, no try left): a huge hammer-like head on a short handle. Shortened to 0.36 of
  the figure's height so the head is not bigger than hers. A new model is the fix when money allows.
- `shortbow-rogue`: one short arrow is fused into the bow (it sticks out sideways at the grip).
- `scimitar-ranger`: a long hilt and a short curved blade. `handaxe-hatchet`: a chunky blue double hatchet, more
  toy than tool. `flail-fighter`: a long red-purple handle.
- Static heroes (Dottie, Ozzie, Sister Marigold) have no bones: their hands are full in the model (Dottie a pie
  and a hammer, Ozzie a book, Marigold a bread basket and a raised open hand), so their weapons ride at fixed
  places by the hand (Dottie's greatsword at her right hip, Ozzie's staff beside him); nothing closes round a grip.
- Some rigged models carry baked weapons that show beside the held ones: Nettle's curved blade at her hip, Krug's
  stave across his back.
- Not seen in a two-seat game; the attack moves and effects are the other agent's (weapon-moves.js, toon-\*.js).

## A lesson for docs/LESSONS.md (not this job's file)

The remote screen kept the first staff after the new file was copied: `tools/eye_proxy.py` sends `art/` with
`Cache-Control: max-age=3600` and the screen's Chrome keeps its profile across stop and start, so a changed model
under the same name is served from the cache for an hour. Rule: after changing a model, in the page run
`fetch('/art/<path>', {cache: 'reload'})` for each changed file, then `go` again (or give the file a new name).

## The fix round (2026-11-17)

Findings of the screen critic and the code reviewer, checked against the files and the screen; shots in
`recordings/weapons/fix/` (git-ignored; `hands/sheet-<hero>-<skin>.png` is front, right, left and behind in one
picture).

- **Static heroes hold their weapons now** (`content/catalog/figures.json` `offsets`, figure heights, the model
  faces +Z, its right hand on -X):
  - Dottie: her right hand holds the model's own pie up, her left fist the model's own hammer. Both slots now sit
    in that left fist: right `[0.15, 0.48, 0.14]`, left `[0.19, 0.47, 0.15]` (a little out, so a javelin drawn
    beside the greatsword stands next to it, not inside it). The baked hammer still shows in the same fist: hiding
    it would need a `hide` capsule in figures.json (not this job's field).
  - Ozzie: both hands hug the book. Right `[-0.17, 0.5, 0.05]`: a staff stands at his right side (any closer and
    it covers his face from the front and from the right); a dagger there runs along his forearm under the book.
    Left `[0.03, 0.6, 0.15]`: his left hand on the book. In play the dagger is drawn into the first free hand,
    the left (his right holds the staff), so it shows in that hand.
  - Marigold: offsets kept (mace in the raised palm); her mace is now 0.3 of her height (was 0.36): the head is
    smaller, but from her right side it still covers her face (the raised hand is beside her head).
- **The greatsword no longer reaches into the next square**: `rest` `side` (it stands up in the fist, its edge to
  the front, its flat to the sides), length 0.75 (was 0.85, forward). `side` is the shield's rest, used for a
  sword: the attack moves turn it about the grip from there like any other rest.
- **longsword-paladin**: length 0.55 (was 0.62): its tip no longer reaches the next square's figure.
- The greataxe (dev page only, no barbarian hero) in Dottie's left fist covers her face from the front: its head is
  at her head's height. Set it when a barbarian hero exists.
- **shield-paladin**: `lean` 16, length 0.48, grip 0.5. The forearm no longer cuts the top rim and the fingers no
  longer show through the face. Do not move it with `grip`: a new grip also moves the line the hand holds (the
  median of the points at that height), and at 0.66 the whole forearm came out in front of the shield.
- **Krug's pack shortsword** has its own skin `shortsword-ranger` (`props/Sword_Bronze.gltf`, CC0 kit model),
  so the rogue's sword is not seen on the ranger.
- **Server**: `game/rules/armed.py` `melee_use(item, default)`: a thrown weapon (a javelin) used in melee is
  `spear`; both `_stabs` (armed.py) and `_reach` (weapons.py) use it. Test: `tests/rules/test_armed.py`.
- **Dev page**: the heroes stand on a diagonal, 5 squares across and 5 down
  (`web/dev/weapons-cast.js`): a close view from the front or a side has nobody in line behind. The rack is at
  the far end (`z = H - 3.5`). The row view looks along the diagonal from 45 degrees.
- **Not fixed (needs money)** (the regeneration below replaced the mace, the shortbow and the scimitar): the models of the mace (a barrel head), the shortbow (a fused arrow across the
  grip), the scimitar (hilt as long as the blade), the flail (stiff ball, plain pole), the handaxe (blue toy double
  axe) and the strap lump at the back of shield-paladin. Suggested order of retries: mace, shortbow, scimitar,
  flail, shield-paladin, handaxe. This round's brief gave the cap as $7.00 ($0.10 left, $0.30 a try).
  `docs/spend.md` has a note that the owner raised the cap to $8.50; it was not in the brief, so no call was made
  on it: a brief that names the new cap can spend those 5 tries.
- **Not mine, for the other agent** (files under web/js/board/figures/ and web/dev/fixtures/; all three done in the
  regeneration below):
  `cue-rules.js` line 101 builds a given thing as `{item}` and loses its skin for the 650 ms flight;
  `web/dev/fixtures/hero-items.js` still names the removed skins `blade-bronze`, `spear-wood`, `bow-wood`,
  `shield-wooden`; `docs/notes/pie.md` line 29 still names `shield-wooden`.

## The regeneration (2026-11-17)

The owner allowed $1.50 more ("Yes, $1.50 more"; the job's cap is now $8.50): 5 Tripo tries at $0.30, same settings,
style line and shrink as the first build (`docs/spend.md` has every line; `art/kit/models/made/README.txt` the
prompts and tasks). Balance 1540 to 1390: **150 credits, $1.50; the job: 28 tries, $8.40 of $8.50**.

| try | prompt (the object; then the style line) | verdict |
|---|---|---|
| mace-cleric 2 | a one-handed flanged mace: a long slim handle, two thirds of its length; a small round sun-gold head, flanges like sun rays | **used**: a red-brown handle and a small gold sun-rayed head; it reads as a mace |
| shortbow-rogue 3 | a small dark recurve bow standing on its own, wrapped grip, string relaxed; only the bow, no arrow and no quiver | not used: a real recurve bow, but again a short arrow and a knob fused across the grip |
| scimitar-ranger 2 | a scimitar: a long curved single-edged blade, three quarters of its length; small guard; short hilt in green cord | **used**: long curved blade, gold guard, short green hilt |
| flail-fighter 3 | a one-handed flail: a short plain handle with a ring on top; a short chain of four links from the ring; a spiked ball at its end | not used: the ball is fused on the handle's lower end (a morningstar with a chain loop). The old flail stays |
| shortbow-rogue 4 | a small dark recurve bow seen from its side: a slim stave, a wrapped grip, the tips curling forward, one thin string; the stave and its string its only two parts (the word "arrow" only in the negative prompt) | **used**: a clean recurve stave, no arrow, no quiver; its string came out only as two short pieces |

- **The 5th try** went to the shortbow, not the flail: both were still bad, but the bow is carried by five heroes
  (the flail by Dottie alone), and its failure had a likely cause to remove (the word "arrow" in the prompt); the
  flail had failed three ways with three wordings (no chain, a long pole, the ball fused on).
- **Files**: `mace-cleric-2.glb`, `scimitar-ranger-2.glb`, `shortbow-rogue-2.glb` (new names: the remote screen
  keeps `/art/` files for an hour). The replaced `mace-cleric.glb`, `scimitar-ranger.glb`, `shortbow-rogue.glb` moved
  to `art/kit/raw/made/`; raw downloads and Tripo's pictures: `art/kit/raw/made/<skin>-try<N>.*`.
  `content/kit/models/made.json`, `docs/CREDITS.md`, the README updated.
- **The fit** (`content/catalog/skins.json`, turns from the scratch turn tool, the rest by eye on `weapons.html`):
  - `mace-cleric`: turn [104, -90, -59], **lean 25**, length 0.4 (was 0.3), grip 0.25. Without the lean the handle
    crossed Sister Marigold's face from her right side; leaned 25 degrees forward it clears it from all four sides.
  - `scimitar-ranger`: turn [103, -63, -58], length 0.55, grip 0.1 (the middle of the short hilt), rest forward.
  - `shortbow-rogue`: turn [32, 89, 0], length 0.5 (was 0.58), grip 0.45 (was 0.5). At 0.58 / 0.5 the lower tip
    touched the ground beside Nettle; now it is off the ground on Nettle and Tansy.
- **Blows** on `figures.html` (frozen frames): the mace chops on Roman and Dottie, the scimitar cuts on Roman and
  Nettle, the bow is raised, drawn in profile with the nocked arrow and loosed on Roman, Nettle and Dottie.
  The flail and the shield were not replaced, so their blows were not filmed again.

### The leftovers

- **Dottie's baked hammer: not hidden.** Capsules were measured by casting rays from the weapons page into her mesh
  (the hammer head sits in front of her left thigh, the handle runs back through the fist to a knob behind her
  hip). Five capsules took it all away, but the hammer is fused with her thigh plate: the cut left a dark hole in
  the plate and torn shards under the fist; with fewer or smaller capsules a piece of the head floated in the air.
  As the brief says, the capsules came out again: her fist still shows the hammer beside her weapon.
  Shots: `recordings/weapons/regen/dottie-fist-close2-*.png`, `dottie-fist-close3-*.png`, `dottie-fist-close4-*.png`.
- **A thing given from a pack keeps its skin** (`cue-rules.js` `givenHeld(item, takerBefore, takerAfter, packs)`):
  when the taker's hands are full, the skin is the taker's new pack entry of that item, else the giver's own pack
  entry; `cue-things.js` passes the packs from the figures' snapshots. Test first:
  `tests/js/figures-cue-rules.test.mjs` "a thing that goes into a full-handed taker's pack keeps its skin".
- `web/dev/fixtures/hero-items.js` names the items' default skins of `content/catalog/items.json`;
  `docs/notes/pie.md` line 29 no longer names `shield-wooden` as used; `docs/heroes.md` example names `dagger-steel`.
- `staff-crystal`, `dagger-bronze`, `mace-bronze` removed from `content/catalog/skins.json`. Still named only in
  self-contained test data (`tests/js/figures-designs.test.mjs` builds its own `staff-crystal`) and in the dev
  fixtures' own catalogue (`web/dev/fixtures/skins.json`, a separate world): neither reads the content catalogue.

### Still not right

- `flail-fighter`: still the long purple pole with a stiff ball (no try left). `handaxe-hatchet`: as it was.
  `shield-paladin`: the strap lump at its back is still there (no try left).
- `shortbow-rogue-2`: its string is only two short pieces; at play distance the bow is a thin stick.
- The new mace's head looks dark brown, not gold, in the page's light from some sides.
- Dottie's hammer (above).

Shots: `recordings/weapons/regen/` (git-ignored): `final-<hero>-<skin>-<front|right|left|behind|play>.png` and the
sheets `final-*.png`; `blows/sheet-<who>-<weapon>.png` and their frames.

## Where the work stopped (2026-11-17, the owner's pause)

Done: the 17 models and their fit, the attack moves, the 2D effects, one independent review with its fix round,
and the regeneration (mace, scimitar and shortbow replaced; 28 tries, $8.40 of the $8.50 cap; no try is left).
Everything was stopped for the pause: no server, no screen, no agent.

After the pause the lead did this (2026-11-17):

- Looked at the regeneration's shots: the new mace (a slim handle, a gold sun head, in Marigold's raised hand) and
  the new scimitar (a long curved blade in Krug's fist) are good.
- `nice -n 19 make check`: exit 0, 1953 pytest, 1195 node tests.
- A real game on two test screens (run `weapons-lead1`, shots in `recordings/weapons/lead/`): the ranger Krug took
  his longbow and shot Gorp (hit, 7), the fighter Dottie walked to Nib and struck with the greatsword (hit, 12), the
  fight ended. `dm.errors()` was empty on both screens and the server log has no traceback. The shots caught the
  roll cards, not the effect frames: the effects were seen only on the dev page.
- The second critic was stopped before it reported (the owner asked for speed).

**The owner's verdict on the look (2026-11-17):** "They're not holding anything ... you just glue the weapon to
whatever the shape of their arm is" and "as if we took two unrelated things and glued them together." The cause is
the heroes' hands, not the weapons: Roman and Nina have a hand bone and no finger bones; Krug, Nettle, Tansy, Vex,
Rue and Pyrrick have finger bones that the game never closes; Dottie, Ozzie and Marigold have no skeleton and hold
other things in the model itself. Nothing was redone on his word ("I don't want you to now start redoing
anything"). A grip pose for the heroes with finger bones is the free first step, if he wants it.

Still weak, known: the flail (a purple pole, three tries failed), the paladin shield's strap lump, the handaxe (a
blue toy; no hero carries it), the new shortbow's string (two short pieces), Dottie's baked hammer in the fist that
holds her weapons (a hide cut left holes), the static heroes' weapons sit beside the hand.
