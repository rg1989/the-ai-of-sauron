# Karnholt and the first slice of The Invitation (package D, 2026-11-19)

The second campaign's first playable slice, all data: the world `karnholt-vale`, its act `the-invitation`, the zone
`karnholt` (a mountain village at dusk), ten people and one risen dead at the lych-gate. No code was changed. No
paid call of any kind was made.

## Files

| What | File |
| --- | --- |
| the world, the act, the zone | `content/worlds/karnholt-vale/world.json`, `acts/the-invitation.json`, `zones/karnholt.json` (new) |
| three kinds of the dead | `content/catalog/kinds.json`: `risen-dead`, `risen-pale`, `grave-brute` (appended) |
| eleven voices | `content/catalog/voices.json`: `lord`, `tobias`, `emeric`, `abram`, `luca`, `pell`, `henrik`, `ilona`, `sabine`, `dorka`, `marta` (appended) |
| the ground painting | `content/kit/index.json` `grounds.karnholt` (px 2400 x 1792, sha256, bytes, usd 0.06, made 2026-11-19) |
| six recipes | `content/kit/recipes/karnholt-{inn,stone,cottage,church,belfry,hut}.json` (new) |
| eleven sets | `content/kit/sets/{karnholt-well,lych-gate,churchyard-wall,varga-gate,pine-dark,pine-crooked,grave-marker-unfinished,candle-stand,ledger-desk,bar-shelf,iron-lamp}.json` (new) |
| SRD changes, music | `docs/CREDITS.md` |
| five tracks | `music/{village/grim,tavern/grim,temple/mysterious,crypt/dread,castle/mysterious}/` (copied from the archive) |
| the generators, the odds script, shots, runs | `recordings/karnholt/` (git-ignored): `karnholt_zone.py`, `karnholt_act.py`, `write_recipes_sets.py`, `grid.py`, `henrik_odds.py`, `odds.txt`, `v1-*`, `v2-*`, `p*`, `play1..3/` |

The content was written in a scratch copy of `content/` and copied into the tree only when the copy's check said
"The content is sound." and the tree's check after the copy said so too (else it backed out): the server never saw
a broken world.

## The zone

- **48 x 36 squares** on the 2400 x 1792 painting (50 px a square; the brief's 2750 x 2060 was not the file's
  size). The rows were laid from the painting with a cell grid drawn over it (`grid.py`): walls on the painted wall
  lines, every building where the painting has its floor. The inn is an L (x 2..16, y 9..21) with its yard of packed
  earth fenced by railings and open to the square at rows 18 and 19; the church (x 29..42, y 3..9) and its bell
  tower (x 26..29, y 4..8); the headman's house (x 31..41, y 20..26); Marta's hut (x 43..46, y 11..15); three
  cottages and the smithy south-west. The well is a 2 x 2 set on the painted ring (centre [24.0, 17.95]).
- **Dusk:** `diorama.lighting` and `tint` are `dusk`; sight (`light`) 7; nine iron lamps (square, inn door, church
  porch, lane, headman's door, the pass road). Windows glow; roofs read dark against the snow.
- **Doors:** the inn's double door (east), its yard door; the headman's front and side doors; Marta's door; the bell
  tower's own door (south): all open. Locked (lock 18 or 20, which nothing opens: see "What the engine cannot do"):
  the church door, the tower-to-church door, the three cottages and the smithy ("every door barred before dark").
- **Exits, all closed:** the castle road (W1..Z1, `castle-varga`): "The lord's gate is shut across the castle road,
  and it will not open tonight."; the pass road (V36..AA36, `carrow-pass`): the rockfall; the lych-gate (AV18..AV20,
  `churchyard`): "chained shut for the night, and Father Emeric will not unchain it before morning."
- **Sets made from kit models:** the Kenney graveyard kit's pillars, iron fence, stone walls, crypt roof, cross and
  pines (none of its five figures), the props pack's cabinet, bottles, book, candles. A lych-gate at the lane's end
  with the churchyard wall north and south; the lord's iron gate across the castle road; an unfinished ash grave
  marker leaning by Marta's hut; the headman's ledger desk; the inn's bar cupboard.
- **Objects with finds:** the well, the lord's gate, the church door (the headman's notice), the lych-gate (three
  open graves), the unfinished grave marker (FOR TOMAS, MY SON, WHO; a miller's chisel), the headman's ledger (leads
  `the-bargain`), the bar's slate (leads `guest-at-the-inn`), the bell rope in the tower (leads
  `bell-ringers-master`), the inn's fire, a barred cottage.

## The act

- `tone`, `intensity: grim`, `magic`, `role` (the act-voice note: "a grave gothic tale for grown-ups, told slowly by
  a winter fire ..."), `cover` the cover picture, `defeat: slay`, `refuge` the church porch with the brief's line, no
  companion, the seven ready heroes, eleven house rules in this world's voice (no "page").
- **Zones:** `karnholt` (start); `churchyard` (opens with `who-rose`), `castle-varga` and `carrow-pass` (open with
  `the-invitation`, which only the DM finishes), all `built: false`. `carrow-pass` is a fourth name the brief did
  not list: an exit needs a zone id.
- **Quests:** `the-invitation` (told), `pale-daughter` (Tobias, told), `who-rose` (Marta, `{"gone": ["henrik"]}`),
  `locked-church` (Emeric, told), hidden `guest-at-the-inn`, `bell-ringers-master`, `the-bargain` (told). Level 2
  when `who-rose` is done.
- **Cutscene** `pass-closes` (start): the narrator's rockfall line, Luca walked down the road to the heroes (X29),
  two lines, walked back to the well.
- **People and where they stand:** Dorka E12 behind the bar; Abram L12 by the fire, facing the door; Sabine O13 at
  her table; Tobias AI23 by his ledger and Ilona AM25 by his hearth; Luca W19 at the well; Emeric AJ11 beside the
  locked church door; Pell AB10 at the tower's foot (a dagger in hand); Marta AR17 by her hut; the lord X3 before his
  gate; Old Henrik AU19 at the lych-gate, facing it (east), sight 3, `life: []`, no stats of his own (the kind's).
  Personas, knows and secrets from sections 2 and 3 of the design. Nobody on the board says Sabine is the lord's
  bride; her secrets hold it.

## Decisions

- **The lord cannot be fought: `side: "friend"`, posted, no attacks.** The engine's only gate against a blow is the
  side: a friend is never in a fight and a hero's blow is refused (`game/table/stage_attack.py`: "Lord Aurel Varga
  is on Vex Brimbuckle's side.", seen live). A flee rule cannot run through a closed exit (it needs a built zone),
  and leaving him off the board would have dropped one of the ten. The cost: his ring and plate wear the friend's
  colour, the refusal's words call him on the hero's side, and the board list tells the DM "friend". The persona and
  a house rule say what he is and that no blow, spell or trick touches him tonight.
- **The church is locked for good in this slice** (no act opens a door): `locked-church` is the DM's to finish
  (told) when Emeric is persuaded; its summary promises only "a reason to believe again", not an open door.
- **The bell is in the tower, which has its own unlocked door** (the painting shows none; added on its south wall),
  so ringing it (the trick) is playable; the tower's door into the church is locked.
- **The risen dead are not spawnable.** `spawnable` is global: a spawnable zombie would be in the Dappled Downs'
  prompt and its DM could bring it into Thimblewick. `who-rose` names the figure (`henrik`), not the kind.
- **Henrik's numbers are the kind's, unchanged** (the odds below): the SRD zombie is a fair first fight.
- **No windows of hearts, no red chimneys:** every recipe has `chimney: false` and `window-arched`; `dress: false`
  (no flower boxes). Kenney parts are greyed (`grey: 1`) and tinted.
- **ElevenLabs ids are borrowed placeholders** (see "Still wrong").
- **Music:** nothing in this engine plays a zone's music (`ambience` is read by no code; only the title theme
  plays). The zone says `"ambience": "village"`, and the five archive tracks the design names are copied into
  `music/` in the archive's `<place>/<mood>/` layout, ready for when it does.

## Checks (real output)

```
uv run python -m game.content check                          The content is sound.
nice -n 19 uv run pytest -q tests/content tests/rules tests/voice
  1 failed, 912 passed: tests/voice/test_voice_catalogue.py::test_no_two_speakers_heard_in_one_zone_share_an_elevenlabs_voice
  (40 voices, 29 ElevenLabs ids: see "Still wrong")
nice -n 19 node --test "tests/js/board-*.test.mjs"           tests 354, pass 354, fail 0
```

## The fight's odds (`recordings/karnholt/odds.txt`, 2000 fights a line, every pair of the seven ready heroes)

Henrik as written: the kind's hp 15, AC 8, slam +3 1d8+1. "blow": a hero walks up behind him and strikes first;
"saw": he acts first. Plain: the first attack on the sheet; best: spells too.

| level | policy | opening | worst pair | worst win | median win | a hero down |
| --- | --- | --- | --- | --- | --- | --- |
| story | plain | blow / saw | roman+pyrrick | 94.5% / 95.1% | 100% | 9.8% / 9.1% |
| story | best | blow / saw | roman+nina | 98.6% / 100% | 100% | 7.1% / 0.5% |
| easy | plain | blow / saw | roman+pyrrick | 83.0% / 86.6% | 100% | 14.8% / 13.3% |
| easy | best | blow / saw | roman+nina | 96.5% / 100% | 100% | 9.8% / 0.5% |
| standard | plain | blow / saw | roman+pyrrick | 70.1% / 73.8% | 100% | 21.1% / 19.0% |
| standard | best | blow / saw | roman+nina | 93.8% / 100% | 99.9% / 100% | 14.2% / 0.6% |
| hard | plain | blow / saw | roman+pyrrick | 50.9% / 55.4% | 99.6% / 99.8% | 30.0% / 27.4% |
| hard | best | blow / saw | nina+rue / roman+nina | 85.2% / 100% | 98.8% / 100% | 22.7% / 1.1% |

The worst plain pair is the two wizards swinging quarterstaffs at +1. Before and after are the same numbers: no stat
was changed. `tools.odds` itself is wired to the pie fight in Thimblewick, so the count is a scratch script on its
own loop (`tools/odds_fight.py` `play`, `tools/odds_policy.py`): `recordings/karnholt/henrik_odds.py`.

## The look (`web/dev/board.html`, remote headless screen, port 9405; devserve 8811)

The dev page has no `world` query and loads the first world's zones, so the zone was loaded with
`board.load("karnholt", "karnholt-vale")` in the page (`recordings/karnholt/load.js`). Shots: the whole zone from
four sides at play distance `v1-whole-y0.png`, `v1-east.png`, `v1-north.png`, `v1-west.png`, `v2-whole-y0.png`
(after the fixes); close `v1-church-close.png`, `v1-inn-door-close.png`, `v1-headman-close.png`,
`v2-lych-close.png`, `v2-gate-close.png`, `v2-headman.png`; from above `v2-cottages-top.png`, `v2-inn-top.png`,
`v2-church-top.png`, `v2-hut-top.png`; open, with a hero inside `v2-inn-open.png`, `v2-inn-open-y180.png`,
`v2-headman-open.png`. Fixed after the first look: red brick chimneys and heart-shuttered windows (gone), the
lord's gate had no bars between its pillars (the gate model was a swung leaf: now iron fence bars), the lych-gate
was oversized (smaller), the well was rust red (greyer). No board error, no console error.

## Two seats against the real DM (GLM; `VOICE=off`; host on the screen, guest by the API with its stream open)

- **play1** (`recordings/karnholt/play1/`, Vex host, Nina guest): `p02-stories.png` the selector shows two stories
  with The Invitation's cover; `p03-lobby.png` its seven heroes; prologue, opening and the cutscene (`p05-*`); both
  walk into the inn (`p06-*`); Vex asks Dorka at the bar (beats 40-50), Nina asks Abram by the fire (62-67,
  `p07-talk-abram.png`); both walk the lane, Nina asks Marta (87-93: "That's Henrik. Henrik the miller ..."); Vex's
  blow opens the fight, Henrik surprised (`p09-fight-start.png`); Nina names him and promises Tomas's marker: the
  DM's catch, `rested` cue, fight over, `quest_done`, both heroes level 2 (109-121, `p11-lay-to-rest-b.png`). Then
  the lord: a blow is refused, the castle road exit refuses with its reason, he speaks (`p12-the-lord.png`).
- **play2** (Krug host, Rue guest): the cutscene card `p2-open-12.png`; Henrik beaten instead: Krug's scimitar,
  `slain` cue, `quest_done`, level 2 (beats 39-81). 18 DM answers over both runs, 0 dropped lines.
- **play3** (Roman, Nina; after the `role`): Tobias and Ilona answer in the act's voice (`p3-tobias.png`); Roman
  reads the ledger: the DM opens `the-bargain` and the screen shows "New quest: The bargain" (`p3-ledger-1.png`);
  the story drawer's quest list (`p3-quests-drawer.png`).
- Against `docs/acceptance.md` (its Thimblewick lines read for this act): no invented person on the board; every
  speaker stood on the board; what was done was shown (hit, slain, rested, walks); turns: one current fighter, End
  turn, no turn outside the fight; the checks of `tools/playthrough/checks.py` on both streams found nothing.

## Voices (Kokoro; auditions `recordings/karnholt/voices/<id>.wav`, never played)

lord `bm_fable` 0.86; tobias `bm_lewis` 0.88; emeric `bm_daniel` 0.86; abram `am_fenrir` 0.84 (en-gb); luca `am_liam`
1.0 (en-gb); pell `am_puck` 1.06 (en-gb); henrik `am_adam` 0.72; ilona `bf_emma` 0.96; sabine `bf_isabella` 0.9;
dorka `bf_alice` 1.02; marta `af_aoede` 0.86 (en-gb). None shares a base voice with the narrator or any of the eleven
heroes (the check counts every hero file, not only the act's seven, and the spawnable kobold).

## Still wrong

- **ElevenLabs:** the eleven new voices borrow the ids of Dappled Downs speakers never heard in Karnholt, named
  "placeholder until the owner picks one: ...", so `game.content check` passes but
  `test_no_two_speakers_heard_in_one_zone_share_an_elevenlabs_voice` fails (it wants every id unique). No other id is
  documented in the repo and ElevenLabs was not called. Shared: lord=folio, tobias=professor, emeric=wobbler,
  abram=huffington, luca=crumpet, pell=snikk, henrik=grand-pie, ilona=fizzwick, sabine=maple, dorka=gilda,
  marta=granny. The lead decides.
- **The dusk sky light is violet:** under it the Kenney stone (lych-gate pillars, the lord's gate pillars) and the
  slate roofs still read purple, though greyed and tinted; the lamps read olive in their own glow; the thatch roofs
  are warmer than the rest. The doors (red church door, green house doors) and the arched windows' blue shutters are
  the kit's painted pieces and stay storybook.
- **The bar** is a long table, not a counter; there is no counter model.
- **A painted wall line shows as a pale sill at the foot of some walls** (the headman's south wall), where the
  painting's wall is up to half a square off the slab. It reads as a foundation; no repaint was made.
- **The DM:** called Vex "girl" twice (he is a man); moved small facts (Henrik "dead three weeks", Marta carves the
  markers, "Marta's son" in the ledger); Luca once took Abram's "sixty years" trait; before the gate text was fixed
  the lord said "The gate is open to you" (the exit and the house rule now say it will not open tonight). In play3
  the DM rolled a failed check and then the same check again, which succeeded.
- **Figures load late on the remote screen:** the first frame in the inn showed Abram and Sabine as rings only; they
  were there a few seconds later.

## What the engine cannot do (for the lead)

- No act or rule opens a locked door (`game/rules/board.py` `locked_cells`; only a walk through an unlocked door
  adds to `Game.doors_open`): the church cannot be opened by the story. An `opens` for doors (by quest) or an `open`
  act would.
- `spawnable` is one flag for every campaign (`game/dm/prompt.py:129`, `game/table/stage_things.py`): a kind cannot
  be spawnable in one act only.
- No zone music: `ambience` is read by no code; only the title theme plays.
- `new world` refuses a world folder that exists (`game/content/new_world.py` line 24), and the lead's `casting.json`
  made it: the world was started with `--content` on a scratch copy.
- `web/dev/board.html` has no `world` query (it calls `board.load(zoneId)`): a second world's zone needs a console
  call.
- `tools/odds.py` is wired to Thimblewick's pie fight (`tools/odds_setup.py` THIEVES, `new_game`).
- An unattackable person exists only as `side: "friend"`, which shows as an ally.
