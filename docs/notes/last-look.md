# The last look and the last engine faults of the gothic campaign (package Q4, 2026-11-19)

The zones `karnholt` and `churchyard` could not lose the last of the first campaign's storybook colours because the
board could not tint some pieces and had no light for a grey dusk; and four small faults in play. Each is now a
general rule in data, with today's behaviour as the default: the first campaign's zones and its two DM prompts are
unchanged. No paid call of any kind was made: the DM in the play was GLM on the flat subscription, voices off.

## Files

| What | Files |
| --- | --- |
| tints (page) | `web/js/board/diorama/house-doors.js`, `house-walls.js`, `house-roof.js`, `tile-models.js`, `set-stand.js`, `set-melt.js` (dye, `lampLight`), `crystal-look.js` (new: moved out of `set-melt.js`) |
| the zone's own light | `web/js/board/diorama/lighting.js` (new), `diorama/index.js` (one call) |
| checks | `game/content/check_tints.py`, `check_lighting.py` (new), `check.py` (two imports, two lines), `check_mature.py` (`guards`), `check_gone.py` (`cue`) |
| refusal words | `game/dm/acts/refusal_words.py` (new), `game/dm/acts/interlude.py` |
| lines after a figure is gone | `game/dm/after_gone.py` (new), `game/dm/turn.py` (one call in `attempt`, `_after_gone`) |
| the fade cue | `game/rules/defeat.py` (`REST_CUES`, `end_cue`), `game/table/stage_defeat.py`, `web/js/board/figures/cue-end.js`, `cues.json`, `cues.js`, `cue-rules.js`, `web/js/ui/framing.js`, `web/dev/figures.html` |
| guards | `game/dm/board_bonds.py` |
| content | `content/kit/recipes/karnholt-{inn,stone,church,belfry,cottage,hut}.json`, `varga-mausoleum.json`; `content/kit/sets/{iron-lamp,varga-gate,lych-gate,karnholt-bar-counter,coffin-waiting,varga-tomb}.json`; `content/worlds/karnholt-vale/zones/{karnholt,churchyard}.json` (`diorama` only); the act (three lines, below) |
| docs | `docs/contracts.md` (1.2 gone and romance, 1.3 lighting and tints, 3 the fade cue), `docs/SPEC.md` (5d, 8), `content/README.md`, skills `dressing-a-zone`, `writing-world-content` |
| tests | `tests/dm/test_interlude_refusal.py`, `test_turn_after_gone.py`, `test_jealous_guards.py`, `tests/content/test_check_tints.py`, `test_mature_guards_check.py`, `tests/table/test_gone_fade.py`, `tests/js/board-piece-tint.test.mjs`, `board-lighting.test.mjs`, `figures-cue-fade.test.mjs`; `tests/js/figures-cue-rules.test.mjs` (the contract's cue list gained `fade`) |
| scripts, saves, shots | `recordings/last-look/` (git-ignored): `work/shots.sh`, `same.sh`, `fade.sh`, `game-look.sh`, `tint.py`, `zone_look.py`, `look-*.json`, `prompts.py`, `jealous.py`, `drive.py` |

## Part A: the look

### 1. Every piece can be tinted from data

A tint is `"#rrggbb"` and multiplies the piece's own colours, on that piece's own material (never a shared one).
Left out, the piece is exactly as before.

| piece | where the tint lives | code |
| --- | --- | --- |
| a door painting (both faces of the leaf) | recipe `doorTint` | `web/js/board/diorama/house-doors.js` `addDoor` |
| a window painting with its shutters (the lit glass is not tinted: lamplight stays warm) | recipe `windowTint` | `house-walls.js` `windowMaterials` |
| a painted gable and the plaster triangle behind it | recipe `roof.gableTint` | `house-roof.js` `addGableEnds` |
| a tile's model (a barrel, a chair) | zone `tiles3d` choice `tint` | `tile-models.js` `onSquare` (as `dye`) |
| a run (a table, a bench, a bed) and the things on it | zone `tiles3d` `run.tint`, `run.top[].tint` | `tile-models.js` `onRun` |
| a placed set, every part (a shared set darkened in one zone only) | zone `models[]` entry `tint` | `set-stand.js` `standing` |
| any set part | the set's part `tint` (as before: in place of the model's colour) | `set-melt.js` |

In the melt (`set-melt.js`) a part's `dye` multiplies after the set's own `tint`, then cloth and brightness
(`coloured`), and is part of the material key, so a dyed piece never shares a material with an undyed one.

**One more knob, found by looking:** a set part's `"lampLight": 0 to 1` (default 1), how much of the lamps' light out
of doors it takes. The iron lamp's post and head stood in the bright core of their own lantern's light (a glow lamp
lights everything within a square of it whatever way it faces: `indoors.js` `lampLight`), so they read as brass or
khaki whatever their colour. `lampDimmed` scales that one term of the shader (`room-light.js`'s street lamps), as the
crystal look already did for a crystal's own faces. The iron lamp says 0.03 (0.15 still left its head khaki close up: `t-lamp-near.png` against `t-lamp-near-003.png`), the pillars of the lord's gate and of
the lych-gate 0.12 (the gate's lamp washed the left pillar pale). To keep `set-melt.js` under 300 lines the crystal
look moved, unchanged, to `crystal-look.js`.

Checks: `game/content/check_tints.py` (recipe tints, tiles3d and models tints, a set part's tint and `lampLight`).

### 2. A light for a grey dusk

`diorama.lighting` is a preset's name, as before, or the zone's own values over a preset
(`web/js/board/diorama/lighting.js` `lightingOf`, called once in `diorama/index.js`):
`{"preset": "dusk", "sun": {"colour", "strength", "from"}, "sky": {"top", "bottom", "strength"}, "shadow", "ground",
"seen", "cutout", "shade", "haze", "lamps", "indoor", "indoorFill", "figureFill", "post": {...}}`. The fields are the
presets' own (the brief's "ambient" is `sky`, its "fog" is `haze`); sun, sky and post replace the preset's field by
field, the rest whole; colours "#rrggbb"; the sun's `from` made a unit; no `preset`: the hour's, as `sky` does. A name
returns the very preset object, so nothing about a zone with a name changes. Check: `game/content/check_lighting.py`
(a name of the board's presets, a test reads `presets.js` for them; every field's shape). No new preset was added:
the override was the better of the two the brief allowed, and the grim dusk lives in Karnholt's data.

### 3. The two zones

**Karnholt** (`content/worlds/karnholt-vale/zones/karnholt.json`, the recipes `karnholt-*`):

- Light: `dusk` with a cold grey-blue sky (`#6b7686` over `#2e2a28`, 1.3), a low cold sun from the west (`#8d9bb0`,
  1.7, from `[-0.9, 0.22, 0.35]`), shadows 0.55, the ground and cut-outs cooled (`[0.66, 0.7, 0.78]`), a dark
  blue-grey haze, every lamp and window lit, warm rooms. No violet anywhere; the lamps read amber against it.
- Shutters of the inn and the church: `windowTint` `#9a7a5a` (a warm brown cancels the blue: dark grey shutters).
- Gables of the stone houses and the church: `gableTint` `#4a6a9e` (a cold blue cancels the ochre); the inn's
  timber gable `#646266`, as its walls.
- Doors: `doorTint` `#a39c94` on every Karnholt recipe (a little greyer, darker oak).
- Inn: walls `#646266`, and inside dark boards (`walls.inside: "wall-boards"`: its own place text says "a long low room
  of dark boards"; the cream plaster inside read yellow in the fire's light).
- Stone: the headman's house and smithy `#949ca4`, the church and bell tower `#9aa2aa` (cooler grey stone).
- Furniture: barrels, crates, chairs, beds, benches and tables `#5a6070` (a cold tint takes the orange out: dark
  weathered wood); the bag `#5a5650`; the things on the tables `#6a6e78`.
- Sets placed: the three hearths (`hearth-kettle`, shared with Thimblewick) `#7a8494` through the zone's entry (grey
  stone; the fire is emissive and keeps its colour); the woodpile (shared) `#8a8580`; the bar shelf and the
  headman's ledger desk `#5a6070`; the bar counter's mugs and bottle `#6e665e` (its own set).
- Lamps: `iron-lamp` glow `#ffb24a` (the board deepens a glow's colour: this one lands amber-orange on the snow, where
  `#ff8f3a` landed salmon), `lampLight` 0.03.

**The churchyard** (`churchyard.json`, `varga-mausoleum`), from its note and its shots: the night was navy blue, the
lamps brass, the shed's crates and barrel orange, the mausoleum's gable ochre (seen from the east), the waiting coffin
pale beige plastic, the tombs beige.

- Light: `night` with a greyer sky (`#3c4456` over `#191b21`), a cold grey sun, the ground `[0.44, 0.48, 0.6]` and the
  cut-outs cooled less blue, a near-black haze.
- The mausoleum: `gableTint` `#4a6a9e`, `doorTint` `#8a847c`.
- The shed: crates and barrel `#5a6070`; `coffin-waiting` `#5e5248`; `varga-tomb` `#7c8086`.
- The lych-gate's pillars `lampLight` 0.12.

No recipe, set or preset of the first campaign was changed: every set changed is used only by Karnholt Vale's zones
(`hearth-kettle` and `woodpile` are tinted through Karnholt's own entries, their files untouched); the recipes are
the `karnholt-*` ones and `varga-mausoleum`.

### Shots (`recordings/last-look/`, git-ignored)

Board dev page (`web/dev/board.html?zone=<id>&world=karnholt-vale`, devserve 8820, headless screen 9417 on the test machine,
muted), driven by `recordings/last-look/work/shots.sh`; the same views before and after:

- before: `b0-karnholt-*.png`, `b0-churchyard-*.png`; after: `a1-karnholt-*.png`, `a1-churchyard-*.png`. Karnholt:
  `whole-y0`, `-y90`, `-y180`, `-y270` (four sides), `square-play`, `inn-play`, `inn-west-play`, `inn-door-close`,
  `inn-open-y0`, `inn-open-y180`, `inn-open-bar-close`, `inn-open-hearth-close` (the inn with its roof open),
  `church-close`, `church-east` (the gable), `headman-south`, `headman-open`, `headman-open-y180`, `gate-close`,
  `lych-close`, `lamp-close`, `cottages-play`, `cottage-open` (the after set adds `lamp-head`). Churchyard:
  `whole-y0..y270`, `path-play`, `gate-close`, `graves-close`, `maus-close`, `maus-play`, `maus-east`, `crypt-open`,
  `crypt-open-y180`, `yew-close`, `shed-close`, `shed-open`.
- the steps between: `k1-*` (the first light), `k2-*`, `k3-*`, `k4-*`, `c1-*`; `t-lamp-head*.png` (a lamp close up,
  with and without its glow sprites).
- Thimblewick, the same view before and after: `b0-thimblewick-ref-y0.png`, `-y90.png`; `a1-thimblewick-ref-y0.png`,
  `-y90.png`.
- after the last fixes (the hearth's fire undyed, the lamp at 0.03, the table things): `a2-karnholt-*.png`
  (`whole-y0`, `square-play`, `church-close`, `inn-open-y0`, `inn-open-hearth-close`, `lamp-head`, `headman-open`,
  `lych-close`), `a2-churchyard-*.png` (`whole-y0`, `maus-close`, `gate-close`).
- figures in the real game (port 8821, `recordings/last-look/look/`: the Q2 play's save with Roman moved to X7 and Nina
  to AR19), the play screen on the headless screen: `g2-lord-gate-close.png`, `-play.png`, `-y180.png` (the lord at his
  gate: a dark figure with a pale face against the lit snow behind the bars, the lamp beside him dark iron, its pool
  amber), `g2-henrik-lych-close.png`, `-play.png` (Old Henrik pale against the dark lych-gate, Marta and Nina readable
  in the cold light); `g1-*` are the same before the lamp's last change (its heads read khaki close to the camera).
  `dm.errors()` was `[]`.
- Thimblewick, the same views from `HEAD`'s page and this tree's in one session (a devserve on 8822 over a `git
  archive HEAD` of `web` and `content`, beside mine on 8820): `s-thimblewick-{y0,y90,well}-8822.png` and `-8820.png`;
  pixels differing by more than 8 of 255: 0.019 %, 0.000 %, 0.000 % (the moving water and flag), mean difference
  0.017, 0.008, 0.005. The before/after pair of the first session (`b0-` / `a1-thimblewick-*`) shows the same
  scene at a slightly different zoom (a fresh screen's size), the same colours.
- the fade on the figure dev page (`web/dev/figures.html?cast=karnholt-vale/sabine,karnholt-vale/luca`):
  `f1-sabine-before.png`, `f1-sabine-fade-300ms.png` (standing still, no light), `f1-sabine-fade-900ms.png` (half
  faded where she stands, no light), against `f1-sabine-rested-300ms.png`, `-900ms.png` (the pale light and its motes
  rising through her). `figs.board.errors()` `[]`.

## Part B: four faults in play

### 4. A passing "no" does not end a scene

`game/dm/acts/refusal_words.py` `refuses(said)`, used by `game/dm/acts/interlude.py` (the old one-line pattern is
gone). A line refuses when a clause of it (cut at `. ! ? ; : ,`, dashes and quotes, a leading "and", "but", "please",
... taken off) begins with or is a refusal word (no, stop, don't / do not, not now, enough, wait, leave me, let go),
or anywhere it says not now / tonight / like this / yet, leave me alone, get off, get away, let me go, pull or draw
away, push away, walk away, turn away, back away, step back, change one's mind, change the subject, let's move on,
not ready, rather not, can't do this, stop it / this / that, please stop, no more, sleep alone, to my own room, say
no, tell her no, shake one's head; or "I don't want" / "does not want" (not "I don't want this night to end" or "I
don't want to stop"); or "I will not" / "I won't" before anything but a short list of passing verbs (flinch, fear,
bite, let, leave, stop, ...). After a refusal word, short lists say what makes it passing: "no" before a thing ("no
teeth", "no candle", "no one") passes, before "please", "more", "I", a name after a comma, or nothing it refuses;
"don't" before "stop", "flinch", "be afraid", "leave", "let" passes; "stop talking", "wait for me", "enough talk" pass.
Anything not in those lists is a refusal: when in doubt the rule protects the player.

Tests: `tests/dm/test_interlude_refusal.py`, 24 refusals and 22 passing lines (both lines of the Q2 play among them),
curly quotes, and the act opening for one and refusing the other.

### 5. Lines after a figure is gone

`game/dm/after_gone.py` (`ended_now`, `gone_step`), called from `game/dm/turn.py` `attempt`: a `say` by, or an act
whose `who` is, a figure that an earlier step of the same reply ended (caught, slain or rested: gone now and not in
the reply's base) is dropped and logged ("step 4: a line by sabine dropped: an earlier step of this reply ended
them"); every other step is kept; it is not a problem, so no repair round and no cut. A figure gone before the reply
began is refused and repaired as before. Decision: acts too, not only lines: in the crypt it was an act with `who`
Sabine (step 6, after the catch) that cut the reply and lost the quest step.

Tests: `tests/dm/test_turn_after_gone.py` (scripted replies: a caught Gorp's line and emote dropped, the narrator line
and Nina's emote after them kept, one brain call; a name in `by`; a slay act's rested creature and the step after it;
someone gone before the reply still repaired).

### 6. A creature that leaves by a bargain fades without the pale light

A creature's `gone` words may say `"cue": "rested"` (the default) or `"cue": "fade"` for the rested way
(`game/rules/defeat.py` `REST_CUES`, `end_cue(status, own)`; `game/table/stage_defeat.py` sends it;
`game/content/check_gone.py` takes `cue` in a slay act, "rested" or "fade"). The board's `fade` cue
(`web/js/board/figures/cue-end.js` `fade`): it drops what it holds, stands a moment (400 ms), fades out where it stands
with no light, and is gone. `cues.json`, `cues.js`, `cue-rules.js` (`CUES`, `LEAVING`), `ui/framing.js` (the camera
frames it as the other ends) and `web/dev/figures.html` (a "fade" button) know it. Lady Sabine's `gone` says
`"cue": "fade"`.

Tests: `tests/js/figures-cue-fade.test.mjs`, `tests/table/test_gone_fade.py`; `tests/js/figures-cue-rules.test.mjs`'s
list of the contract's cues gained `fade`.

### 7. Jealousy for someone else's sake

A `romance` may say `"guards": ["<person id>", ...]`: the JEALOUSY fact is on the BOARD when any hero is close or
lover with a guarded person, whatever the guard feels for that hero (`game/dm/board_bonds.py` `_guards`): "JEALOUSY:
Captain Luca Brandt (luca) is jealous: Ilona Dragan is close to Nina, and Ilona Dragan is one Captain Luca Brandt
guards as their own." A pair named in both `jealous_of` and `guards` is told once (the `guards` line). The check
(`check_mature.py`) takes `guards` as it takes `jealous_of`. Luca guards Ilona; the lord guards Sabine and Ilona.
THE ROMANCES line of the prompt is not changed (it still says "jealous of"; `game/dm/prompt_mature.py` is not this
package's file).

Tests: `tests/dm/test_jealous_guards.py`, `tests/content/test_mature_guards_check.py`. On the real act
(`recordings/last-look/work/jealous.py`): Nina close to Ilona and Roman Sabine's lover give the Luca line and two
lord lines; Dorka (jealous of Sabine, a stranger to Roman) gives none.

### The edits to the act file (each read again just before, exact text edits)

`content/worlds/karnholt-vale/acts/the-invitation.json`: in Lady Sabine's `gone`, `"cue": "fade"` after her `rested`
words; in Captain Luca's `romance`, `"guards": ["ilona"],` after `"jealous_of": ["ilona"],`; in the lord's `romance`,
`"guards": ["sabine", "ilona"],` after `"jealous_of": ["sabine", "ilona"],`. Nothing else.

## The play (port 8821, GLM, `VOICE=off`, `recordings/last-look/crypt/`)

The crypt-fixes play's save, set back before the bargain (Sabine here, neutral, 34 HP at AO8, no fight; Krug, Nina and
Luca in the crypt), driven by the API (`recordings/last-look/work/drive.py`, a copy of the crypt-fixes driver on
8821). Nina: "I lower my dagger and step aside from the door. Go, then, Lady Sabine. We take your bargain: you tell us
every door of his castle, and you leave this valley tonight and never come back." One brain call, 10.6 s:

- beat 885 Sabine tells the doors; 886 `cue: fade` `{"who": "sabine", "how": "befriend"}`; 887, 888 the narrator;
  the log: "step 4: a line by sabine dropped: an earlier step of this reply ended them"; "0 dropped", no repair.
- 889 `quest_done` "The Varga crypt", then Luca's line, 892 `quest_done` "The Invitation" and the cutscene "The
  invitation" (beats 894 to 901). In the crypt-fixes play the same moment lost its quest step.
- Beats: `recordings/last-look/crypt/beats-bargain.jsonl`; log `server.log`.

## Decisions

- Recipe tints sit beside the piece they tint (`doorTint` by `door`, `windowTint` by `window`, `gableTint` in `roof`
  by `gable`), not in a block: a recipe's `door` stays a piece name the check and the board read as they did.
- A tile's tint travels in the plan as `dye`, not `tint`: a single's `tint` already means "in place of the model's
  colour" for the 3D forms of pieces (`solids.js`); a placed set's `tint` (zone `models[]`) dyes every part.
- The window's tint is on its painting and shutters only: the glass pane carries the lamplight of the room.
- The gable's tint also tints the plaster triangle behind the painting (it shows through the painting's gaps).
- The zone's own light over a preset rather than a new `gloaming` preset; no new preset name.
- `lampLight` on a set part (not a change of the glow lamp's rule, which lights the first campaign's crystals).
- The crystal look moved to its own file to keep `set-melt.js` under 300 lines (no behaviour change; the board tests
  pass as before).
- Piece 5 drops acts on an ended figure as well as its lines (the crypt's real fault was an act).
- The refusal rule keeps "change the subject" and "move on" from the old pattern; "goodnight" alone is not a refusal
  (too many passing lines say it).
- `defeat.end_cue` and a few lines in `stage_defeat.py`, `check_gone.py`, `cues.js`, `cue-rules.js`, `framing.js`,
  `web/dev/figures.html` and `tests/js/figures-cue-rules.test.mjs` are outside the brief's file list: a new cue cannot
  play without them.

## What still reads storybook, and why

- **The paintings are cartoon paintings** with black ink outlines: the stones of `wall-stone` and `gable-fieldstone`,
  the half-timbering, the slates, the cobbles and the snow of the ground. A tint darkens and cools them; only a
  repaint (by script, or a paid painting) changes their drawing.
- **The pines** are Kenney's low-poly faceted trees: dark now, still faceted.
- **The crypt's candles and tombs** are smooth Kenney shapes; the candles read as cream wax blobs (left: they are the
  crypt's lit flames).
- **A lamp very close to the camera** still reads brownish under its own glow sprite at the closest zoom; at play
  distance its post and head are dark iron (`a1-karnholt-square-play.png`).
- **The pale strip at the foot of some walls** is the ground painting (unchanged, as Q2 noted).
- **The mausoleum door** (`door-round`) keeps its little round window: no other door painting fits better.

## Not finished, or still wrong

- **No independent critic** has judged the shots (R14); the look was judged by me alone.
- **The interlude refusal and the jealousy for someone else's sake were not played** on two seats against GLM: tested
  only, and the JEALOUSY lines computed on the real act (`jealous.py`). The bargain (pieces 5 and 6) was played by
  the API on one save, not on two screens: the fade was seen on the figure dev page, not in that play.
- **The narrator still moved Sabine after her end** in the play ("At the crypt door she pauses."): a narrator line,
  which the lint lets give a gone creature a few verbs; not this package's rule.
- **THE ROMANCES line of the prompt** still says only "jealous of" (`prompt_mature.py` is not this package's file):
  the BOARD fact carries `guards`.
- **The lord at his gate** reads as a dark figure: his face is pale and his outline clear against the lit snow, but
  his coat is near black in the cold light; a lamp of his own (`figureFill` of the zone's light is 0.12) would lift
  him and everything else at night; left for the owner's taste.
- The shadows of the low sun are soft and faint at play distance (the sun is 1.7 against a sky of 1.3): stronger
  makes the snow glare; a taste call.
- Karnholt's plain edge band still reads lighter than the snow (as crypt-fixes noted).

## Checks (real output, at the end)

```
uv run python -m game.content check                                   The content is sound.
nice -n 19 uv run pytest -q -p no:cacheprovider                       2989 passed in 58.49s
nice -n 19 node --test --test-concurrency=2 "tests/js/*.test.mjs"     tests 1668, pass 1668, fail 0
uv run ruff format --check <the 18 Python files I changed or added>   18 files already formatted
uv run ruff check <the same>                                          All checks passed!
npx eslint <the 17 page and test files>                               (no output: clean)
npx prettier --check <the same, and cues.json>                        All matched files use Prettier code style!
```

No failure in a file that is not mine. The first campaign's two prompts (system and turn), built by `HEAD`'s `game`,
`content`, `tests` and `cues.json` (`git archive HEAD` in a scratch folder, `recordings/last-look/work/prompts.py`)
and by this tree, `cmp`: identical. Thimblewick, Roman L23, Nina J23, Nib caught: 16703 bytes; the Underburrow,
Roman F5, Nina G5: 13262 bytes.

Tests written for this package: `tests/dm/test_interlude_refusal.py` (49), `tests/dm/test_turn_after_gone.py` (4),
`tests/dm/test_jealous_guards.py` (4), `tests/content/test_mature_guards_check.py` (1),
`tests/content/test_check_tints.py` (7), `tests/table/test_gone_fade.py` (5), `tests/js/board-piece-tint.test.mjs`
(9), `tests/js/board-lighting.test.mjs` (5), `tests/js/figures-cue-fade.test.mjs` (2).

## Stopped after

The headless screen 9417 (and its watchdog, by PID), devserve 8820 and the HEAD devserve 8822 (by PID), the game
servers `crypt` and `look` on 8821 (by their PID files).
