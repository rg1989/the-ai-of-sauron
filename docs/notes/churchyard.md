# The churchyard, the crypt and the rest of The Invitation (package D2, 2026-11-19)

The second campaign's act now plays from its first line to its end: the zone `churchyard` (night) with the Varga
mausoleum and its crypt inside, five foes (two named dead, three of the lord's wolves), Lady Sabine's flight to the
crypt and her last stand there, the key Pell carries, the hunter's three tools, four new quests, three new cutscenes
and level 3. All content: no code was changed, no paid call of any kind was made (the DM was GLM on the flat
subscription, voices off).

## Files

| What | File |
| --- | --- |
| the zone | `content/worlds/karnholt-vale/zones/churchyard.json` (new) |
| the lych-gate exits opened both ways, the gate's place text | `content/worlds/karnholt-vale/zones/karnholt.json` |
| people, quests, cutscenes, house rules, levels | `content/worlds/karnholt-vale/acts/the-invitation.json` |
| kinds `wolf`, `pack-leader`, `night-bride` | `content/catalog/kinds.json` (appended) |
| items `ash-stake`, `holy-water`, `hand-mirror`, `crypt-key` (each `"worlds": ["karnholt-vale"]`) | `content/catalog/items.json` (appended) |
| skins `ash-stake`, `hand-mirror`, `holy-water-flask`, `key-crypt` | `content/catalog/skins.json` (appended) |
| seven voices: `wolf`, `pack-leader`, `anselm`, `bartos`, `wolf-grey`, `wolf-lean`, `wolf-leader` | `content/catalog/voices.json` (appended) |
| the wolf's `front` (0, was 270) and the pack leader's `looks` | `content/catalog/figures.json` (those two entries) |
| the two made props in the made catalogue | `content/kit/models/made.json` |
| 14 sets | `content/kit/sets/{headstone-round,headstone-cross,headstone-carved,headstone-bevel,grave-cross-wood,headstone-fallen,coffin-lid-split,old-yew,varga-tomb,sabine-coffin,crypt-candles,crypt-urn,grave-tools,coffin-waiting}.json` (new) |
| the mausoleum's recipe | `content/kit/recipes/varga-mausoleum.json` (new) |
| SRD changes and the act's own numbers | `docs/CREDITS.md` |
| generators, scratch content, odds, runs, shots | `recordings/churchyard/` (git-ignored): `work/build.py` (with `sets.py`, `zone.py`, `act.py`), `work/install.py`, `work/show.py`, `work/odds_level.py`, `work/tune.py`, `work/drive.py`, `odds/`, `play1/`, `play2/`, `*.png` |

Every change was written by `work/build.py` into a scratch copy of `content/` (built from a pristine copy of the tree)
and copied in by `work/install.py` only after the copy's check said "The content is sound."; the installer refuses a
tree file someone else changed since (it stopped once, when another agent gave the items `worlds`; the build was
merged to the new form and installed after).

## The zone (48 x 36 squares, 50 px each, on `art/kit/grounds/churchyard.jpg`)

- Laid from the painting with a labelled square grid (`work/cellgrid.py`) and a colour pass that found the 22 plots
  and the 3 holes. The main path rows 17 to 20 from the lych-gate (A18..A20, west edge) east to AQ; the north branch
  up to the top edge (X1..AA1, a closed exit to `castle-varga`: "drifted shut with snow, waist deep").
- **The Varga mausoleum**: one T-shaped building, box [32, 0, 16, 15], recipe `varga-mausoleum` (grey stone 3.0 high,
  slate gable roof, `door-round`, no windows). The hall x 32..47, y 0..10 (the crypt, interior 14 x 9), the porch x
  37..42, y 10..14, its double door AN15/AO15 on the porch's south wall: `"lock": {"key": "crypt-key"}, "kept_by":
  ["pell"]`. Walls stand on the painted rim (the rim inside or just under the slab).
- **The tool shed** x 38..45, y 26..33 (recipe `karnholt-hut`), door AP27; inside crates, a barrel, Marta's spades and
  a new coffin with ILONA pencilled inside its lid (object).
- **Graves**: a headstone set at the head of each of the 19 plain plots (five kinds, scaled 1.7 to 2.0, greyed);
  the three open graves are `pit` squares (blocking, seen through) with `rubble` heaps where the earth is painted,
  a toppled headstone (`headstone-fallen`) at each head and split coffin boards on the heaps. North of the path:
  Anselm's; south: Henrik's (nearest the gate) and the deep grave, Bartos's, its lid chopped through from inside.
- **The old yew** (south-west): five Kenney pines, dark and squashed broad round a trunk, blocking a 5 x 5 footprint
  over the painted dark patch (hides: true).
- **The crypt**: four Varga tombs, Sabine's open coffin on a plinth (object AN5: a long black hair on the earth in
  it), four candle sets with glows, two urns in the porch. Place "The Varga crypt" (AO7): music `crypt` `dread` /
  `combat` / `boss: bride`, ambience `crypt`.
- **Night**: `diorama.lighting` `night`, `light` 5, two iron lamps (inside the lych-gate, by the crypt door), the
  candles. Zone music `churchyard` `grief` / `dread` / `combat`, ambience `winter-wind`.
- **Objects**: the three open graves (U11, S21, X21: names, how they were dug, HE DID NOT RUN, HE KNOCKED), the
  mausoleum door (AN15: VARGA ... AND HIS BRIDE; the oiled lock), the open coffin, the old yew (wolves sleep under
  it), Marta's coffin. Seven places.

## The act

- **Zones**: `churchyard` built, `"opens": {"quest": "who-rose"}`. Karnholt's lych-gate exits AV18..AV20 lose
  `closed` and arrive at A18..A20; the churchyard's arrive back at AV18..AV20 (checked both ways).
- **People added** (after Henrik): `anselm` (risen-pale, V13, sight 3, facing west over his grave), `bartos`
  (grave-brute, X26, greataxe in his right hand), `wolf-grey` (AJ13), `wolf-lean` (AS13), `wolf-leader`
  (pack-leader, AE13), the wolves group `varga-wolves`, sight 5, cone 240; the leader flees `alone` to B19, out
  through A19, to Karnholt Z4 (beside his master's gate). Each with persona, knows, secrets and three ways.
- **Lady Sabine**: kind `night-bride` (new, so that catch can trick or bargain her away: a `person` cannot be caught),
  `posted: false`, `life: []`, `sight` 2, `"boss": true`, her own numbers (below), `flees: {"when": "alone", "to":
  "AU18", "exit": "AV18", "then": {"zone": "churchyard", "cell": "AO8"}}`, three ways (beat; a bargain, never a
  rest; the mirror, holy water, the dawn), secrets (no reflection, her coffin, she would sell him).
- **Pell** holds the `crypt-key` in his left hand (steal takes a held non-weapon; give; a slain figure drops what it
  holds); his secrets say he serves out of fear and gives the key up. **Dorka** stocks the `hand-mirror`, **Marta**
  the `ash-stake`, **Emeric** the `holy-water`. **Luca** is no longer posted (he may join); **Abram** stays posted.
- **Quests added**: `hunters-tools` (Abram, holds the three tools), `two-more-graves` (Marta, gone anselm and
  bartos), `varga-key` (Marta, `{"unlocked": "AN15"}`), `varga-crypt` (Abram, told); `the-invitation` is now
  `{"quests": ["varga-crypt"]}`; `guest-at-the-inn`'s summary says a mirror tells the truth about a face. Levels: 2
  at `who-rose`, 3 at `varga-crypt`.
- **Cutscenes added**: `lord-at-the-door` (`{"quest": "hunters-tools", "meet": "abram"}`, card
  `lord-at-the-door.jpg`, music `themes/lord`; the lord walks to the inn's yard door M15 and speaks from the
  threshold); `crypt-opens` (`{"quest": "varga-key", "meet": "sabine"}`, card `crypt-opens.jpg`, music
  `crypt/bride`); `the-lords-invitation` (`{"quest": "the-invitation"}`, narrator only, card `interlude-lord.jpg`,
  music `themes/lord`: the castle lights up and the invitation is spoken).
- **House rules** rewritten to fit the prompt: the two rules the engine now says itself (only what is on the board;
  death is real) are gone, the others shortened, three added (the tools, the key, Sabine). The Invitation's system
  prompt is 8992 characters (it was 10208 with the first draft); the Dappled Downs' stays 8998 and keeps "sneezed".

## Numbers (the act's own `stats`; the kinds keep the SRD's)

| foe | as written |
| --- | --- |
| Anselm | the kind's: AC 9, 11 HP, slam +3 1d6+1 |
| Bartos | AC 8, 26 HP, speed 3, greataxe +3 1d10+2 (kind: AC 9, 30 HP, +4 1d12+2) |
| grey wolf, lean wolf | AC 10, 6 HP, speed 8, bite +2 1d4+1 (kind `wolf`: SRD AC 12, 11 HP, +4 1d6+2) |
| pack leader | AC 11, 11 HP, speed 8, bite +3 1d6+1 (kind: AC 13, 22 HP, +5 1d8+3) |
| Lady Sabine | AC 13, 34 HP, speed 6, claws +5 1d8+3 (kind `night-bride`: SRD Vampire Spawn AC 16, 90 HP, claw +6 2d4+3) |

## The odds (300 fights a line, every pair of the seven ready heroes, both openings, every difficulty)

Counted twice: with the heroes at **level 2**, the level they have in the churchyard (`work/odds_level.py`: the
tool's own counting, `tools/odds_campaign.py count_campaign`, after the game's own `level_up` on each sheet, picks
left unmade), plain and best play; and with `python -m tools.odds --campaign the-invitation --foes ... --all-levels
--policy plain --fights 300` (level-1 heroes, the cautious reference). Sabine is counted in a scratch content with
her standing in the crypt on the foe side (`work/sabine_content.py`), as she is when met there. Cells: worst pair's
win rate / median pair's win rate. Full lines in `recordings/churchyard/odds/l2-*.txt`, `l1-*.txt`; the tables in
`odds/tables.md`. The worst pair is nearly always Roman and Pyrrick, two wizards swinging quarterstaffs at +1 (plain).

| fight | level | blow plain (L2) | saw plain (L2) | blow best (L2) | saw best (L2) | saw plain (L1, tool) |
| --- | --- | --- | --- | --- | --- | --- |
| Anselm | story | 100 / 100 | 99.7 / 100 | 100 / 100 | 100 / 100 | 98.7 / 100 |
| Anselm | easy | 100 / 100 | 99.3 / 100 | 100 / 100 | 100 / 100 | 90.3 / 100 |
| Anselm | standard | 98.3 / 100 | 97.3 / 100 | 99.7 / 100 | 99.7 / 100 | 77.7 / 100 |
| Anselm | hard | 96.0 / 100 | 88.3 / 100 | 98.7 / 100 | 99.0 / 100 | 59.0 / 99.7 |
| Bartos | story | 92.0 / 100 | 85.0 / 100 | 97.7 / 100 | 94.7 / 99.7 | 52.3 / 98.7 |
| Bartos | easy | 68.3 / 100 | 59.7 / 100 | 95.7 / 100 | 91.7 / 99.3 | 27.7 / 97.3 |
| Bartos | standard | 51.3 / 100 | 34.3 / 99.3 | 91.3 / 99.3 | 78.7 / 98.3 | 13.3 / 90.7 |
| Bartos | hard | 29.3 / 99.7 | 21.7 / 98.0 | 71.0 / 98.0 | 56.0 / 94.0 | 4.0 / 77.7 |
| wolves | story | 80.0 / 100 | 59.7 / 100 | 98.7 / 100 | 90.0 / 100 | 24.3 / 96.7 |
| wolves | easy | 47.0 / 99.3 | 25.7 / 98.0 | 87.3 / 99.0 | 71.7 / 96.7 | 6.7 / 82.3 |
| wolves | standard | 36.0 / 96.0 | 11.3 / 92.3 | 68.0 / 94.7 | 40.3 / 87.7 | 1.7 / 58.7 |
| wolves | hard | 18.3 / 86.7 | 6.3 / 74.7 | 39.3 / 81.7 | 20.0 / 70.3 | 1.3 / 42.0 |
| Sabine | story | 50.3 / 99.7 | 39.3 / 99.7 | 90.3 / 99.7 | 83.0 / 99.0 | 14.0 / 94.3 |
| Sabine | easy | 13.3 / 97.0 | 9.7 / 96.0 | 52.0 / 95.7 | 39.0 / 90.3 | 2.0 / 71.7 |
| Sabine | standard | 4.7 / 91.3 | 1.7 / 87.3 | 20.0 / 84.3 | 11.7 / 77.0 | 0.7 / 54.3 |
| Sabine | hard | 1.0 / 76.3 | 1.3 / 65.3 | 4.0 / 67.3 | 1.0 / 56.0 | 0.0 / 32.0 |

Before the tuning (level 2, standard, plain, 200 a line, `odds/probe-*.txt`): the wolves with the SRD numbers
median 26% (blow) and 7% (saw); Bartos with the kind's numbers median 99% / 96% but the worst pair 25% / 11.5%;
Sabine at AC 14, 36 HP median 85.5% / 78%. Only the foes' own `stats` in the act were changed.

## Two seats against the real DM (GLM, `VOICE=off`, port 8800; host on the muted headless screen on the test machine, port
9410, and by the API; guest by the API with its stream open; `work/drive.py`)

**play1** (`recordings/churchyard/play1/`, Krug the host, Nina the guest; story difficulty, standard from the
churchyard on; beats in `beats.jsonl`, the server's log `server.log`):

1. Nina asks Marta, then names Henrik and promises Tomas's marker: `rested`, `who-rose` done, both level 2, the
   churchyard open (`zones_open`) (`p01-henrik-at-rest.png`).
2. Marta gives Krug the ash stake (`give` from stock), Abram names the three tools, Dorka gives the mirror, Nina's plea
   opens the church (`unlock`, `locked-church` done) and Emeric gives the holy water: `hunters-tools` done.
3. Nina walks up to Abram in the inn: **The lord at the door** plays: the lord walks from his gate to the yard door
   M15 and asks, from the threshold, to be asked in; Sabine and Abram answer; he never crosses it
   (`p02-lord-at-the-door.png`). It fired on the second walk near Abram, not the first (below).
4. Krug holds up the mirror to Sabine: no reflection, the DM finishes `guest-at-the-inn` and flees her: the `flee`
   cue through AV18; she stands in the crypt at AO8 afterwards.
5. Nina's steal from Pell fails (5 against 15); her words turn him and he gives her the key (`p03-pell-with-key.png`
   shows the key in his left hand before).
6. Through the lych-gate (`travel`, arrival at A18) (`p05-churchyard-arrival.png`): Krug's blow on Anselm, Nina
   names him and swears the truth to his mother: `rested`. Krug's blow on Bartos knocks the greataxe out of his hands
   (a hit drops what it holds); Bartos misses Krug bare-handed; two of Nina's Sacred Flames and Krug's scimitar:
   `slain`; `two-more-graves` done (`p06-bartos-slain.png`).
7. Krug walks east on the path; the wolves notice him and go for Nina (10 damage in their first round, Nina 5/15);
   Healing Word, Sacred Flame, the scimitar: the grey wolf, the pack leader and the lean wolf slain in four rounds.
8. Nina walks onto the crypt door with the key in her pack: the door unlocked (`doors_unlocked`), `varga-key` done at
   the next settle; she walks to AO12: **The crypt opens** plays (`p08-crypt-opens.png`, the music `crypt/dread`,
   then `crypt/bride` once the fight starts: the boss state).
9. Krug refuses her bargain and strikes; four rounds; at 3 HP she yields and offers the bargain again; Krug accepts:
   the DM finishes `varga-crypt`; Nina lets her go, but the engine made the DM attack (below): Sabine down, she rose
   at 1 HP when the fight ended. `the-invitation` done, **both heroes level 3**, **The invitation** played.

**play2** (`recordings/churchyard/play2/`, the end of play1 with the crypt set back: its save with Sabine standing at
AO8 at full health and neutral, `varga-crypt` and `the-invitation` open, the last two cutscenes not played, after
Sabine got her `night-bride` kind and `life: []`): Nina walks in, **The crypt opens** plays again; Krug holds up the
mirror and Nina dashes the holy water and bids her go back up the castle road: `catch` with `how: trick`, the
`rested` cue (she fades), the DM finishes `varga-crypt`, `the-invitation` done, **The invitation** plays
(`p09-crypt-after-trick.png`). Then the heroes stand beside the crypt's sets and the yew (`p10-*`, `p11-*`,
`p12-*`).

Against `docs/acceptance.md`: every speaker stood on the board; nobody was invented on the board; what was done was
shown (give, unlock, flee, rested, slain, drop, level_up cues); one current fighter, End turn worked, no turn outside a
fight; `dm.errors()` empty and no console message on the host page.

## The look (`web/dev/board.html?zone=churchyard&world=karnholt-vale`, devserve 8812; the play screen)

`b1-whole-y0.png`, `b1-top.png`, `b4-whole-y0.png` (whole, night), `b2-maus-s/e/n/w.png` (the mausoleum from four
sides at play distance), `b1-maus-y0.png` (close), `b3-crypt-open-y0.png`, `b3-crypt-open-y180.png`,
`b3-crypt-open-y90-close.png` (the crypt opened), `b2-gate-close.png`, `b2-yew.png`, `b2-graves-close.png`,
`b2-shed.png`, `b4-graves-play.png`; figures: `fig-wolf-front-0.png`, `fig-pack-leader-front-0.png`,
`fig-wolves-row-0.png` (after the fix), `fig-wolf-front.png` (before: side-on); props in a hand on
`web/dev/weapons.html`: `w-*.png` (first), `w2-*.png`, `w3-ash-stake-side.png` (kept). No board error and no console
error on any page.

Fixed after looking: the wolves faced west at rest (`front` 270 -> 0); the crypt key was drawn huge (its long axis is
the model's z: `turn [-90, 0, 0]`, length 0.14); the stake was held point back (`turn [0, 0, 180]`, grip 0.3); the
mirror was a flat rod (rest `up`, grip 0.2: its face shows from the side); headstones too small and three narrow ones
covered no square (sizes widened so each blocks the square it stands on, scale 2.0); the yew's crown hung over
walkable squares and covered heroes beside it (crown narrowed, footprint 5 x 5); the coffin enlarged on its plinth.

## Decisions

- **The lord at the door** meets **Abram** (the hunter's tools' giver, posted by the fire) and stands at the **yard
  door M15**, not the front door Q12: a cutscene speaker the party does not see walks toward the nearest hero until
  seen (`game/table/stage_moves.py` `into_sight`), and from beside Abram (light 7) the front door's step is out of
  sight, so he would have walked into the inn. The yard door is within 7 of every square within 4 of Abram, and a
  door square is seen as a wall is. So **Abram stays posted** (a follower would carry the meeting out of the inn);
  only Luca can join. The brief let both join; a follower does not fight in this engine anyway (below).
- **A quest `varga-key`** (Marta, `{"unlocked": "AN15"}`) was added so that "The crypt opens" waits for the crypt
  door: `{"quest": "varga-key", "meet": "sabine"}`. A meet alone would have played at the inn.
- **Sabine flees `alone` with no group**: the first turn of any fight with her in Karnholt she runs for the crypt
  (struck, she leaves); exposed by the mirror, the DM's `flee` sends her. Her rule fires only in her own zone, so in
  the crypt she fights to the end.
- **Sabine is a creature** (kind `night-bride`): a `person` cannot be caught (`game/rules/catch.py` `catchable`),
  so neither the trick nor a bargain in a fight could take her off the board, and a person at 0 HP is only "down" and
  rises when the fight ends (seen in play1). With the kind: beaten she is slain, tricked she fades (`rested`).
- **The pack leader's flight ends at Karnholt Z4**, beside the lord's gate: the only built zone it can reach. It was
  slain before it was alone in play1; `tactics.plan` on the saved game with its pack gone gives the flee, a dash of 16
  squares and then Karnholt (25, 3).
- **The key is in Pell's left hand**, so all three ways work (steal takes a held non-weapon; a slain figure drops
  what it holds; give from a holder).
- **The holy water is a trinket**, not a thrown weapon: thrown it would land on the ground and could be used again.
- **The voices**: Kokoro bases free in both zones are few; the five who never speak (three wolves, two kinds) and
  Bartos use non-English Kokoro bases read in `en-gb` (`hm_omega`, `zm_yunjian`, `jm_kumo`, `pm_santa`, `hm_psi`,
  `em_santa`), Anselm `bf_lily`. ElevenLabs ids are borrowed placeholders, named so: the kinds' from Dappled Downs
  speakers (kobold, nib), the churchyard's own from Karnholt and Dappled Downs speakers never heard there. Auditions
  in `recordings/voices/<id>.wav` (never played).
- **The end card** is `interlude-lord.jpg` (the lord at an open gate holding out his hand): no card of its own exists.
- **Sabine's life is `[]`**: her written life names the inn; ambient life went on running for her in the crypt.

## What still looks or plays wrong

- **Past the map's north and east edges the ground mirrors the painting**, so from the north or the east the
  mausoleum's stone floor shows again beyond its walls (`b2-maus-e.png`, `b2-maus-n.png`; `web/js/board/ground.js`
  SKIRT, MirroredRepeatWrapping). The painting puts the building against two edges; a ground painted with earth beyond
  the floor would end it.
- The DM, in play1: told Marta saying she would unchain the gate "come morning" while the exit was open (her secret
  and the gate's text now say she opens it at once; not played again); gave Dorka a line in the third person and
  Sabine one in the narrator's voice; gave Sabine a wine glass she does not hold; said "one pale child at a time"
  (the house rule says there are no children); told the lord walking off into the snow, the wolves "slipping away"
  and the greataxe "heavy at his side" when the board showed otherwise; said "Do you go back for Pell's key" while
  Nina carried it; let Abram speak from the inn while the heroes were at the tower.
- **The lord at the door fired on the second walk near Abram, not on the first** (Nina's walk into the inn ended 2
  squares from him with the quest done; the trigger evaluated on the saved game says due). Not found why.
- The wolves at story difficulty: the two-wizard pair wins 60% of saw openings (plain); with spells 90%.
- Sabine's fight is hard on purpose (standard median 91% / 87% plain); the two-wizard pair loses it.
- The lych-gate set in Karnholt stays drawn shut after the gate opens (a set has no open state).
- The lamps read olive in their own glow (as in Karnholt); the churchyard walls at the west edge read as black slabs
  at night.

## What the engine could not do (for the lead)

- **A player's words were taken for a blow.** Nina said "I step aside from the door and lower my dagger. Go, then";
  the repair round told the DM "Nina's player cast dagger at Lady Sabine, and the reply did not do it: send this step
  first" and the attack was rolled (`recordings/churchyard/play1/server.log` 2652; the declared-attack reading,
  `game/dm/declares.py`). LESSONS O6.
- **A follower never fights**: `join_party` makes a figure a `friend`, and friends stay out of a fight
  (`game/rules/fight.py` lines 25 and 201). "Hard but fair with Abram or Luca beside the party" cannot be counted or
  played; Sabine's numbers are fair for two heroes alone.
- **`join_party` refuses a posted figure** (`game/dm/acts/join_party.py` line 12): Abram and Luca were posted.
- **A cutscene speaker out of sight walks toward the party until seen** (`game/table/stage_moves.py` `into_sight`),
  through any unlocked door: a vampire who may not enter would be walked inside. Worked round with the yard door.
- **No trigger knows where a person stands**: `{"meet": ...}` plays wherever that person is, so "The crypt opens"
  needs the quest `varga-key` to keep it out of the inn; if the heroes take the key while Sabine still sits at the
  inn, it plays there. No act moves a person to another zone on a quest (her move is the DM's `flee`, a prompt rule).
- **A bargain cannot end a fight**: only a catch or a fall takes a foe out; the DM finished `varga-crypt` with the
  quest act while the fight went on. With her creature kind a catch `befriend` ends it, but its words say "laid to
  rest" (`game/rules/defeat.py`).
- **A disarmed creature still swings its weapon's numbers**: Bartos's greataxe fell on the first hit; his stats'
  attack stayed the greataxe (+3, 1d10+2).
- **Ambient life follows a figure into another zone** and uses its act cell there (`game/table/life_options.py`
  `home_of`): Sabine's inn activities ran in the crypt.
- **Holy water has no rule**: it burns only in words, so a trick with it is the DM's catch alone.
- **`tools.odds` counts level-1 heroes only** and a foe must be on the foe side in its own zone: Sabine needed a
  scratch content and the level-2 count a scratch script.
- The odds and the slice's DM moved small facts (Henrik "three winters" dead) as in the slice.

## Checks (real output, at the end)

```
uv run python -m game.content check                                The content is sound.
nice -n 19 uv run pytest -q tests/content tests/rules tests/voice  989 passed in 7.37s
nice -n 19 node --test "tests/js/board-*.test.mjs"                 tests 357, pass 357, fail 0
nice -n 19 uv run pytest -q tests/table tests/dm tests/tools tests/server   1626 passed in 48.56s
```

Earlier in the work `tests/table/test_kind_worlds_play.py` (it pinned Karnholt's kinds to the three risen dead) and
`tests/dm/test_dm_prompt.py:130` (the Dappled Downs' prompt lost "sneezed" when the four new items joined the shared
item list) failed; both pass now, after the other agent's change (items carry `worlds`) and its test update.

Everything started was stopped by PID: the game servers (look1, play1, play2), devserve 8812, the headless screen
9410; no SSH forward left.
