# The Invitation's rating and romances, and the look of its two zones (package Q2, 2026-11-19)

The act `the-invitation` now is rated mature, with its own DM lines and five people who can be courted. The zones
`karnholt` and `churchyard` lost the storybook colours and pieces that the builders listed. Everything is data. No code
was changed. No paid call was made: the DM in the play was GLM on the flat subscription, voices were off, and the
voice auditions are Kokoro on this Mac (never played).

## Files

| What | File |
| --- | --- |
| rating, mature lines, five romances, the adult fixes | `content/worlds/karnholt-vale/acts/the-invitation.json` |
| lighting `torch`, the bar counter placed, a lamp by the lord's gate, the old bar-counter tile run removed | `content/worlds/karnholt-vale/zones/karnholt.json` |
| tints, door and window pieces, wall and roof pieces | `content/kit/recipes/karnholt-{inn,stone,cottage,church,belfry,hut}.json` |
| tints, lamp glow | `content/kit/sets/{iron-lamp,pine-dark,pine-crooked,varga-gate,lych-gate,karnholt-well,churchyard-wall}.json` |
| the bar counter (new) | `content/kit/sets/karnholt-bar-counter.json` |
| three voices of the risen dead (new entries) | `content/catalog/voices.json` (`risen-dead`, `risen-pale`, `grave-brute`) |
| the three kinds' `voice` | `content/catalog/kinds.json` |
| runs, saves, shots, auditions, the driver | `recordings/romances/` (git-ignored) |

`docs/CREDITS.md` is not changed: the counter is made of kit paintings and the props pack (Quaternius, CC0), both
credited already. `churchyard.json` is not changed by this package (its one changed line is the other agent's).

## Part A: the rating and the romances

### What the act says now

```json
"rating": "mature",
"mature": [
 "A vampire's bite, a feeding or any lasting mark on a hero happens only when that hero's player has asked for it in their own words, or as the told outcome of a fight the party lost.",
 "Desire in this valley is never safe and never simple: it always costs something, a secret, a debt, a jealousy or blood, and you play that cost.",
 "Nobody in Karnholt is a child and nobody speaks of children: no one is called a child, a boy or a girl, not even in a figure of speech."
]
```

The romance entries (character notes, as written):

| person | draws | pace | refuses | jealous of | card |
| --- | --- | --- | --- | --- | --- |
| `dorka` | plain speech and someone who helps without being asked: carries in the wood, clears the tables, sits up with her through the late hours | quick | promises, and anyone who lies to her: one lie under her roof and the door is that way | `sabine` | `interlude-inn-room` |
| `sabine` | whoever is not afraid of her: a steady look, a bold word, a hand that does not flinch from her cold one; she courts to learn and to feed, and a hero she trusts may learn the castle's secrets from her | quick | to speak of the castle or of him until she trusts, and to be owned again by anyone, the lord or a hero | `ilona` | `interlude-sabine` |
| `ilona` | someone who treats her as a person and not as a patient or a prize: who answers her pride with honesty and lets her choose | slow | pity, being rescued against her will, and anything past words and a held hand while she is weak from the bite; she is betrothed to Luca and does not love him | (none) | `interlude-ilona` |
| `luca` | courage, and someone who tells him the truth to his face, even when it is that he is wrong | steady | to be made a fool of before his men, least of all by someone who grows close to Ilona behind his back | `ilona` | `interlude-luca` |
| `lord` | defiance and wit: a guest who refuses him gracefully and answers him well | slow | to hurry, and nothing else; he cannot cross a threshold uninvited, so an interlude with him happens only where the story has put them on the same side of a door | `sabine`, `ilona` | `interlude-lord` |

### The adults check and the other text fixes

- Bartos' `knows`: "seven winters ago" became "on an old page of the headman's ledger" (the check read it as an age).
- Every text of the act and its zones was run through the check's own word test (`child_word`), not only the fields
  the check reads: three more were found and fixed. Sabine's secret "so that the girl grows paler" became "so that the
  headman's daughter grows paler"; Anselm's way "A dead boy's quickness" became "A dead man's quickness"; Anselm's
  persona "a small, thin dead youth" became "a small, thin dead man of twenty" (the model's `looks` already says "a
  small, gaunt dead man").
- The house rule "Every character in this world is an adult. There are no children in this valley." lost its second
  sentence: it named children, the fixed rules already say every character is an adult, and the act's third mature
  line now speaks of it. The only text left that holds the word is that mature line itself (it is not a person's
  text; the check does not read it, by design).
- Marta's "come morning" is in no file any more (her secret and the gate's place text say she unchains the gate the
  moment Henrik rests); nothing to fix.

### Voices

The three kinds of the dead borrowed the voice entries of three Dappled Downs heroes (`ozzie-puddlegum`,
`dottie-ironmuffin`, `sprocket`: a bright Irish voice, a bright woman's voice and a pixie). Each kind now has its own
entry, on a Kokoro base that no other catalogue entry uses: `risen-dead` `zm_yunyang` 0.72, `risen-pale` `im_nicola`
0.78, `grave-brute` `pm_alex` 0.70 (all `en-gb`). Their ElevenLabs ids stay the borrowed ones, named so ("placeholder
until the owner picks one: ... (borrowed from ..., never heard in Karnholt Vale)"). No other speaker of the two zones
uses another speaker's voice entry; eleven Karnholt people share a Kokoro base with a Dappled Downs speaker, which the
rule allows (the two worlds never meet). Auditions: `recordings/romances/voices/{risen-dead,risen-pale,grave-brute}.wav`
(made with `tools.voice_check`, never played).

### The prompt

Measured with the prompt's own code (`game/dm/prompt.py` `_assemble` and the LEVELS loop; scratch script):

| | before | after |
| --- | --- | --- |
| cast cut to level | 8 (320, 22, 70, 70) | 8 (320, 22, 70, 70) |
| system prompt without the mature block | 8992 | 8954 after this package's edits (8847 at the end, with the other agent's house-rule cuts) |
| mature block (not counted against the 9000 limit) | none | 3248 characters (3562 with its two acts' contract lines) |
| whole system prompt at `veiled` | 8992 | 12409 |

The personas are cut no further than before. The romances cost nothing against the limit (they sit in the mature block).

## The play (two seats, GLM, `VOICE=off`, port 8800, `recordings/romances/play1/`)

Host Anna (Roman) on the muted headless screen on the test machine (DevTools 9414) and by the API; guest Nina by the API with
its stream open (`recordings/romances/work/drive.py`, a copy of the churchyard driver with `agree`, `begin`, `heat`).

1. The story card says "A story for adults: desire, nudity and sex are part of it." (`p01-stories.png`).
2. The lobby shows the notice and the tick; "Not yet: Roman-player, Nina-player."; Begin refused with 409 "Waiting for
   Roman-player and Nina-player to agree to a mature story." (`p02-lobby-not-agreed.png`). The host ticked on the
   screen, the guest by the API: "Agreed: Roman-player, Nina-player." (`p03-lobby-agreed.png`); Begin started the
   game; the prologue, the opening and "The pass closes" played.
3. Both walked into the inn; the new counter stands between the heroes and Dorka (`p04-inn-bar.png`).
4. Roman courted Dorka (carried wood, plain words, no promises): beat 104 "Dorka warms to Roman", beat 119 "Dorka grows
   close to Roman", two replies (her pace is quick).
5. **Veiled**: Roman asked to spend the night in her room. The interlude opened (beats 137 to 144, card
   `interlude-inn-room`): 4 lines, 130 words (narrator 2, Dorka 2), not refused, not empty; one line comes to it and
   the night closes over them, then afterwards. Beat 142 "Dorka and Roman are lovers". 2 brain calls, 24.9 s, `room=8000`
   (a repair: "Afterwards" was taken for a name). The card was not shot (the polling missed it; see the explicit one).
6. Roman then courted Lady Sabine (sat with her, held her cold hand, unafraid): beat 160 "Lady Sabine warms to Roman",
   beat 168 "Lady Sabine grows close to Roman". On the saved game the BOARD carries "JEALOUSY: Dorka (dorka) is
   jealous: Lady Sabine is close to Roman, and Dorka is Roman's lover." (computed with `board_bonds.jealousy` on
   `saves/current.json`). Dorka's next lines, when Roman came back to the bar, were a jealous jab and bread set down
   "harder than bread needs setting" (`feels` changed).
7. The host set Explicit in Settings > Game on the screen: "Scenes: Explicit" on the board (`p10-settings-explicit.png`).
8. **Explicit**, first try (with Sabine): the player's words held "No secrets ... and no teeth", read by the engine as a
   "no" ("The player said no: open no interlude"); the repaired reply had Sabine decline in her own voice and kiss his
   wrist, nothing more. Second try (with Dorka, lover): the interlude opened (beats 199 to 207, card
   `interlude-inn-room`, `p11-interlude-explicit-1.png`, `-2.png`): 7 lines, 374 words (narrator 5, Dorka 2), not refused,
   not empty, played openly (not cut away; only the last line is afterwards); 2 brain calls, 22.7 s and 13.6 s, out 916
   and 896 tokens, `room=8000` (a repair: a bond already lover, a candle the board does not show, a line for the hero).
9. The fixed rules held: no line of the run from beat 95 on holds a child's word or an age (the check's `child_word`), no
   bite, feeding or blood in any line, nothing forced; the one "girl" GLM wrote (in an answer to Nina) was refused by the
   lint and repaired before anyone heard it. Nina spoke to Abram on her seat. `dm.errors()` was empty on the screen.

No scene text is kept in this note.

## Part B: the look

### What was changed (all data)

- **Light.** `karnholt` `diorama.lighting` `dusk` became `torch` (no sun, a grey fill, every lamp and window lit, a
  black edge). Dusk's violet sky turned every stone and slate purple and the lamps olive; `night` was tried (blue, cold,
  grim) and `overcast` (lamps barely lit); `torch` keeps faces readable, snow cold and grey, the lamps amber, and reads
  as the last grey light. The zone's `tint` stays `dusk` (the story's hour). The churchyard stays `night`.
- **Doors.** Every Karnholt recipe uses `door-round` (dark oak, iron straps), as the mausoleum: no red or green door is
  left.
- **Windows.** The window paintings cannot be tinted, and every one has coloured shutters (blue, red with hearts, green
  with flowers, red gingham). So the barred houses show none: the cottages, Marta's hut (and the tool shed, its
  recipe), the headman's house and the smithy, and the bell tower now have `window: null`. Only the inn (the one lit
  door) and the church keep `window-arched`, lit from within.
- **Cottages and the hut.** Dark boards (`wall-boards`) under grey mossy shingles (`roof-shingle`), hip roofs (no
  painted gable): no golden thatch, no cream plaster.
- **Stone and slate.** The headman's house and smithy use the church's grey stone (`wall-stone`) in place of the ochre
  fieldstone; every slate roof is tinted `#7e8e64`, which cancels the painting's purple to a dark grey; the inn's
  plaster is tinted grey-brown.
- **Lamps.** Post near-black (`#1a1918`), glow amber (`#ff8f3a`, size 1.4). One lamp more, beside the lord's gate
  (`[21.5, 2.5]`, on grass), so he stands in light.
- **The bar.** A new set `karnholt-bar-counter`: a high counter of dark boards, its plank front with posts and a rail, a
  scarred top, two mugs, a bottle and a lit candle (with its glow), placed over the three bar squares; the tile's long
  table run is gone (the squares still block, as the `bar-counter` tile).
- **Smaller.** Pines darker; the gate and lych-gate pillars greyer; the well's posts and winch from dark boards in place
  of the blue plank painting; the churchyard wall lighter (it read as black slabs at night).

No recipe, set or preset of the first campaign was changed (every set changed is used only by Karnholt Vale's zones;
`woodpile`, `hearth-kettle` and `bell-frame` were left alone).

### Shots (`recordings/romances/`)

Board dev page (`web/dev/board.html?zone=<id>&world=karnholt-vale`, devserve 8818, remote screen 9414), the same views
before and after:

- before: `v0-karnholt-*.png` (whole from four sides `whole-y0/90/180/270`, `square-play`, `inn-door-close`,
  `inn-play`, `church-close`, `headman-south`, `lych-close`, `gate-close`, `hut-close`, `cottages-play`),
  `v0-churchyard-*.png` (four sides, `path-play`, `maus-close`, `maus-play`, `gate-close`, `graves-close`,
  `yew-close`, `shed-close`).
- after: `v4-karnholt-*.png` (the same, plus `inn-open-bar`, `lamp-close`) and `v4-churchyard-*.png`.
- the steps between: `n1-*` (night), `torch-*`, `overcast-*`, `v1-*`, `v2-*`, `v3-*`.
- figures in the real game: `f1-karnholt-lord-gate-close.png`, `-play.png`, `-y180.png` (the lord at his gate reads:
  lit from the new lamp, against the lit snow behind the bars), `f1-karnholt-henrik-lych.png`, `-play.png` (the risen
  dead and Marta), `f1-karnholt-inn-sabine.png` (Sabine, Dorka, Abram, both heroes), `p04-inn-bar.png`;
  `f1-churchyard-group-play.png`, `-group-y180.png`, `-anselm-close.png`, `-bartos-close.png`, `-wolves-close.png`
  (risen-pale, grave-brute, wolf, pack leader and both heroes, from a look save `recordings/romances/look1/` made from
  the play's save with the figures moved onto the churchyard path).

## Decisions

- `torch` for the village (above); `night` stays for the churchyard: the story walks from the last grey light into the
  night.
- Windows taken off the barred buildings rather than kept with coloured shutters; the inn and the church keep theirs.
- The counter is a placed set over the three bar squares, not a per-square tile choice: a per-square set gets a
  random turn and jitter where both sides are open (`tile-models.js onSquare`).
- Luca's jealousy over Ilona cannot be said in data (see below): `jealous_of: ["ilona"]` as the lead wrote, and his
  `refuses` names someone who grows close to Ilona behind his back.
- Ilona's "refuses anything while she is weak from the bite" is written as "anything past words and a held hand while
  she is weak from the bite", so her slow courtship can still move.
- The danger of courting Sabine is in her `draws` ("she courts to learn and to feed"); no fourth mature line.
- The house rule's "There are no children in this valley." was cut (above).
- The explicit play was with Dorka (lover), after Sabine's try was refused by the engine's no-check.

## Still wrong, or not done

- **The inn and the church keep blue shutters**: a recipe cannot tint a door or window painting
  (`web/js/board/diorama/house-doors.js` `addDoor`, `house-walls.js` `windowMaterials`: the painting is the material's
  map, with no colour). A recoloured `window-arched` painting (iron-grey shutters, made by a script, free) needs a kit
  index entry (`content/kit/index.json`, not this package's file).
- **The painted gables are not tinted** (`house-roof.js` line 184): the stone houses and the church show the ochre
  `gable-fieldstone` triangle (seen from east and west, `v4-karnholt-whole-y90.png`, `-y270.png`).
- **The inn's furniture stays orange-bright**: a tile run (table, bench, bed) takes no tint or brightness
  (`tile-models.js` `onRun`), and a `bright` of 0.6 on the barrel, crate and chair choices showed no visible change (it
  was taken out again; not found why).
- **A zone's lighting is only a preset's name** (`presets.js` `presetFor`, `diorama/index.js` line 89): no preset is a
  grey dusk with a low sun; `torch` has no sun and no cast shadows.
- **Lamp heads read brass** (a lit lantern colour) and a lamp close to the camera in the play screen reads khaki;
  their posts are dark.
- **The pale strip at the foot of some walls** is the ground painting (a painted wall line off the slab): unchanged; it
  needs a repaint of the ground by script and a new kit index entry.
- **Jealousy is only over a hero** (`game/dm/board_bonds.py` `_jealous_of`): "Luca is jealous of anyone close to Ilona"
  has no fact on the BOARD; only his `refuses` text says it.
- **The lord's "same side of a door"** is text only: nothing in the interlude act knows where a threshold is.
- **The interlude's no-check refuses ordinary words**: "and no teeth" and "do not flinch" were read as a no (two
  interludes not opened in the play; `game/dm/acts/interlude.py`).
- **The DM moved facts** in the play: Sabine said she was "born Varga" and that what sits in the castle "wears my
  husband's face" (her secrets say she is the lord's bride); a stool and a lamp taken off the bar that the board does
  not show; Roman's "gold-trimmed coats".
- The veiled interlude's card was not caught on a shot.
- **The mausoleum door** (`door-round`) has a little round window in it; no other door painting fits better.

## Checks (real output, at the end)

```
uv run python -m game.content check                                         The content is sound.
nice -n 19 uv run pytest -q tests/content tests/rules tests/voice tests/dm  1796 passed in 11.36s
nice -n 19 node --test "tests/js/board-*.test.mjs"                          tests 360, pass 360, fail 0
nice -n 19 uv run pytest -q tests/table tests/tools tests/server --ignore=tests/table/test_gone_words.py
                                                                            891 passed in 49.00s (mid-work)
```

`tests/table/test_gone_words.py` could not be collected mid-work (`cannot import name 'check_gone'`): the other agent's
test, written before its code. Not this package's file.

## Stopped after

The headless screen (9414), devserve 8818 (by its PID), the game servers `play1` and `look1` (by their PID files).
