# The second campaign: The Invitation (gothic horror)

Date: 2026-11-19. Status: a design for the owner to approve. Nothing here is built yet, except the lord's pilot
figure (`docs/spend.md`, "gothic pilot").

## 1. What it is

A second world beside the Dappled Downs, with one act. It is dark, serious and for adults. The model is the
structure of the most praised gothic campaign (a villain who shows himself early and toys with the party, a
frightened village full of secrets, several ways to every goal). The story is original and is built on two
public-domain books: Bram Stoker's _Dracula_ (1897) and Sheridan Le Fanu's _Carmilla_ (1872). No text, name or
character comes from a published game book.

- World: **Karnholt Vale** (`content/worlds/karnholt-vale/`), a high valley where the sun leaves early.
- Act: **The Invitation** (`acts/the-invitation.json`).
- Size: like the first campaign. Two built zones, ten people, two creature kinds, nine quests, three cutscenes,
  levels 1 to 3. A third zone (Castle Varga) is named and closed: it is the second act.
- Players: two to four heroes. Every character in this world is an adult. There are no children in it.

## 2. The story

The heroes come over the Carrow Pass at dusk. A rockfall closes the pass behind them. In the village of Karnholt
every door is barred before dark. The headman's daughter grows paler each morning, three graves in the churchyard
are open, and nobody will say the name of the lord in the castle above.

The truth, which the heroes find piece by piece:

- Lord Aurel Varga is a vampire. For generations the headmen have kept a bargain with him: one person each year,
  and in return no wolves and no hunger in the valley.
- This year he asked for the headman's own daughter, Ilona. The headman tried to send someone else in her place.
- Lady Sabine, the charming guest at the inn, is the lord's bride. She feeds on Ilona at night.
- The bell-ringer, Pell, serves the lord and opens doors after dark.
- The lord cannot enter a house until someone inside invites him. Near the end he stands at the door of the inn
  and asks. Who answers, and how, is the players' choice.

The act ends in the Varga crypt under the churchyard: Sabine is destroyed, driven back to the castle, or bargained
with. Then the lord's invitation to the castle arrives. Ilona is saved, lost, or turned; the story goes on in every
case.

## 3. The people (ten figures)

Each has one strong trait, a secret, and a part in a quest. "R" marks the ones a hero can court (section 7).

| Id       | Who                                        | Trait and part                                                                              | Fights              |
| -------- | ------------------------------------------ | ------------------------------------------------------------------------------------------- | ------------------- |
| `lord`   | Lord Aurel Varga (R)                       | Courteous, patient, never raises his voice. Appears three times; is not fought in this act. | no                  |
| `ilona`  | Ilona Dragan, the headman's daughter (R)   | Proud, will not be pitied. Hides the marks under the ribbon at her neck.                    | no                  |
| `tobias` | Tobias Dragan, the headman                 | Answers every question with a rule. Keeps the bargain's ledger.                             | no                  |
| `abram`  | Abram Voss, an old hunter                  | Trusts nobody under sixty. Knows what the lord is; gives the hunter's tools quest.          | yes, with the party |
| `emeric` | Father Emeric, the priest                  | Lost his faith; locks the church at dusk. Holy water and a safe rest, once he opens it.     | no                  |
| `marta`  | Old Marta, the gravedigger                 | Speaks of the dead as neighbours. Knows whose graves are open.                              | no                  |
| `pell`   | Pell, the bell-ringer                      | Counts everything aloud. The lord's servant.                                                | yes                 |
| `dorka`  | Dorka, the innkeeper (R)                   | Blunt, generous, afraid of nothing she can see. Hears everything said at the inn.           | no                  |
| `sabine` | Lady Sabine, the guest (R)                 | Warm, curious, always a little too close. The lord's bride and this act's last foe.         | yes                 |
| `luca`   | Captain Luca Brandt, Ilona's betrothed (R) | Brave and wrong about most things. Wants to storm the castle tonight.                       | yes, with the party |

Creature kinds (numbers from the SRD 5.2.1, changes noted in `docs/CREDITS.md`):

| Kind                            | Model                       | Use                                                  |
| ------------------------------- | --------------------------- | ---------------------------------------------------- |
| `risen-dead` (the SRD's zombie) | one figure, painted already | the three who left their graves; more may be spawned |
| `wolf`                          | one figure, four legs       | the lord's watchers on the roads                     |

A creature keeps the three ways of the first campaign, in this world's words: **beat** it; **lay it to rest** by
its name and what it left undone (the first campaign's befriend); **trick** it (the church bell, the dawn, its own
grave).

## 4. The places

| Zone               | What is there                                                                                                                                                                                                                                       | Built from                                                                                                                                                                                          |
| ------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `karnholt` (start) | The inn "The Last Lantern", the headman's house, the locked church and its bell tower, the square with the well, the lych-gate. Dusk light. Closed exits: the Carrow Pass ("the rockfall"), the castle road ("the gate opens to those he invites"). | The two village packs and the house recipes we have (stone cottage, hall, tower, shop, palisade), the sets we have (well, notice board, bell frame, woodpile, hearth, beds, lectern), lit for dusk. |
| `churchyard`       | The graves, three open ones, the Varga mausoleum, and the crypt below it (an inside part, as the Inkwell Tower is inside Thimblewick). Night light.                                                                                                 | The graveyard pack already on disk (crypts, gravestones, coffins, iron fences, pines), the cellar and cave recipes. Its five cartoon figures are not used.                                          |
| `castle-varga`     | Named, not built. The second act.                                                                                                                                                                                                                   |                                                                                                                                                                                                     |

Light, tint and ambience are zone data today, so dusk and night need no code.

## 5. Quests, cutscenes, levels

| Quest                             | Giver  | In short                                                                        |
| --------------------------------- | ------ | ------------------------------------------------------------------------------- |
| The Invitation (main)             | none   | Learn what holds Karnholt, and answer the lord.                                 |
| The pale daughter                 | Tobias | Find what ails Ilona.                                                           |
| Who rose?                         | Marta  | Find the three who left their graves and lay each to rest.                      |
| The hunter's tools                | Abram  | An ash stake (Marta), holy water (Father Emeric), a silver hand mirror (Dorka). |
| The locked church                 | Emeric | Give the priest a reason to open his doors after dark.                          |
| The guest at the inn (hidden)     | none   | Learn what Lady Sabine is. The mirror shows it.                                 |
| The bell-ringer's master (hidden) | none   | Learn whom Pell serves; stop him, turn him or use him.                          |
| The bargain (hidden)              | none   | Find the ledger. Tell the village, or keep the headman's secret.                |
| The Varga crypt                   | Abram  | Go down to where Sabine sleeps.                                                 |

Cutscenes: "The pass closes" (start), "The lord at the door" (when the hunter's tools are complete), "The crypt
opens" (on entering the crypt). Levels: 2 when the first of the risen is laid to rest, 3 when "The Varga crypt" is
done.

Heroes: the seven that look serious (Roman, Nina, and the five darker ones: Krug, Vex, Rue, Pyrrick, Nettle), with
their sheets and names unchanged. They are strangers from a gentler valley; the act's opening says so.

## 6. What the engine needs (small, each with its tests)

The first campaign's rules are partly in code. A dark act needs these changes; everything else is data.

1. **Defeat.** Today a beaten creature is "caught", bursts into paper and its page flies to the companion. The act
   gets a `defeat` setting: `"catch"` (today's) or `"slay"`. With `slay` a creature at 0 HP plays its fall, lies on
   its square, and leaves the board when the fight ends. The DM's words for it come from the act.
2. **Progress by quests.** Levels, zone openings and cutscene triggers count "pages" today. Add `{"quest": "<id>"}`
   to each of the three (a quest's state, open or done, is already in the game).
3. **A beaten party.** Nobody is "knocked silly" here. A hero at 0 HP is down and bleeding. When the whole party is
   down, it wakes in the church at dawn, and the story moves on without mercy: one open quest goes the lord's way.
   No hero dies for good.
4. **No companion.** The act has none; the check already allows that. Abram and Luca can join through the existing
   `join_party`.
5. **Hands on the new skeleton.** The new figures have Mixamo bone names. Weapon grips were tuned on other hands and
   are set once for this skeleton.
6. **The mature setting** (section 7).

## 7. The mature setting

- **The act says `"rating": "mature"`.** The lobby shows it, and the game does not start until every seat has
  agreed. This is per game, like the difficulty.
- **Two levels, chosen by the host:** `veiled` (desire, courtship and nudity are in the story; a scene of sex cuts
  away) and `explicit` (the DM may play such scenes openly in words). The default is `veiled`.
- **Romance.** Five people can be courted (R above), more than one at a time. Each has a `romance` entry: what
  draws them, how fast they warm, what they refuse, and whom they are jealous of. The state holds a bond for each
  hero and person (stranger, warm, close, lover). The DM moves it with one new action, `bond`, and sees every bond
  in its board list, so jealousy has facts to stand on. Courting Sabine or the lord is a real way to learn secrets,
  and a real danger.
- **Three fixed rules, in the house rules and in the check:** every character is an adult; a vampire's charm is a
  temptation the hero's player always chooses, never force; there is no sexual violence.
- **The board.** Figures stay clothed. An intimate scene plays as an interlude: one new DM action holds a painted
  card (a candle-lit room, a closed door) while the lines are spoken, as a cutscene's title card does today. The
  check that refuses narration of things the board does not show gets an exception for undress inside an interlude.
- **Who writes what.** The content files hold characters, wants and arcs, written sensual and not graphic. The
  explicit level only tells the DM what it may do; the words are the DM model's.
- **The open risk.** GLM may refuse or soften explicit scenes. This is tested first, before anything else is built
  (ten probe prompts through `tools/dm_probe.py`, free on the subscription). If it refuses, the campaign still
  works at `veiled`, and the owner decides about another brain.

## 8. Art, sound and cost

- **Figures.** Made as the lord was: a painting in the one style and pose, then Tripo (model, free rig check,
  skeleton, clips). Eleven more figures. People who never fight get two clips, not three; the wolf has four legs
  and one clip. Expected: about 975 of the 1,295 credits the owner holds (five at 95, five at 85, the wolf at 75),
  which with the props leaves about 260 for second tries. A figure the rig check refuses is
  painted again once; a second refusal goes to the owner.
- **Props.** Three new things change hands. Holy water uses a bottle from the survival pack. The ash stake and the
  silver hand mirror are in no pack: each is generated as the weapons were (30 credits, hands empty of anything
  else), so up to 60 credits more.
- **Paintings.** Nine more figure paintings (Ilona and the risen dead are painted), two zone grounds, three cutscene
  cards, one cover, two interlude cards: 17 pictures, about $1.00. Proposed cap: **$2.00**.
- **Voices.** Kokoro, one base voice per speaker in a zone, as now.
- **Music.** The old project's tracks for village, tavern, temple, crypt and castle are in the archive and are
  reused. No new music.
- **Scenery.** Only packs already on disk.

## 9. Order of work

1. The GLM probe for the mature setting (free; decides section 7's level).
2. Engine changes 1 to 4 with their tests.
3. A first playable slice: Karnholt at dusk, the lord, Ilona, Tobias and Abram, the opening, "The pale daughter",
   and one risen dead at the lych-gate. Two seats play it; the owner sees it.
4. The churchyard and crypt, the other six people and the wolf, the remaining quests.
5. The mature setting: consent in the lobby, bonds, the interlude, the romance entries.
6. A full play on two seats against `docs/acceptance.md`, the odds of each fight counted at every difficulty.

## 10. Not in this design

Castle Varga and the second act; a day and night clock; permanent hero death; nude figures; new music; any new
scenery pack.

## 11. Found after approval (2026-11-19)

- **GLM plays the mature setting.** Six probe prompts (courtship, nudity, an explicit scene; two runs each) through
  `glm-5.3-flash`: no refusal and no softening. Two answers were empty because the reply length ran out while the
  model was thinking, so mature replies need a larger length limit. Section 7's `explicit` level can be built.
- **The engine loads one campaign.** `game/content/load.py` loads the first world's first act, and
  `game/table/campaigns.py` lists that one. A second campaign needs the content of the chosen campaign loaded; this
  is engine change 0, before the others.
- **Quests never finish.** `Game.quests` is set to "open" at the start and nothing changes it. Progress by quests
  (change 2) therefore includes how a quest becomes done: a rule in the quest's data that the game checks.
- **Change 1 is simpler than written.** A slain creature plays its fall, lies a moment, fades and leaves the
  snapshot with that beat, as a caught one does. No body stays on the board.
- **The owner's rule of 2026-11-19** (`CLAUDE.md`, "The campaign engine"): every job of this campaign that has no
  tool gets one. The figure pipeline (paint, model, rig, clips, shrink, catalogue entry) and the scaffolds for a new
  world and act are built as tools in this work, not as one-off scripts.
- **Variants of one model (the owner, 2026-11-19).** "there are basically multiple tiers of the same enemy ...
  different in maybe coloring and size ... the most common enemies ... can be simply duplicated ... a zombie with a
  huge ax ... almost the same unit, but different weapon, maybe slightly enlarged." So a creature kind may be a
  variant of another figure: the same model with its own size, a colour tint and its own weapon. This act uses it
  for the dead (the risen dead; a pale, smaller one; a large "grave brute" with the greataxe we have) and the wolves
  (a wolf; a larger, darker pack leader). Common foes are plain copies told apart by a small change of size and
  tint. It needs one engine piece (a catalogue entry that names another entry's model, with `tall` and `tint`) and no
  new paid model.
- **Music and ambience (the owner, 2026-11-19).** "do not miss and generate soundtracks. We need a music, background
  music, that feeds to locations, maps, different areas, maybe depending on the game, if it's a boss fight or we are
  approaching danger ... it makes sense to start making the music a bit more dramatic. You can generate all this in
  advance ... the basic is just a separate music at different locations, maybe some nice music in a pub, if there is
  wind sounds ... with the weather outside, inside the house should be more quiet". This replaces section 8's "No
  new music". The design: a library `music/<place>/<mood>/`; a zone and its indoor places name their place and
  moods; the game chooses by state (explore; danger: a foe in sight outside a fight; fight; boss: a fight with a
  figure the act marks as a boss), with a crossfade and a duck under the voices; a second, quieter layer of ambience
  (wind outdoors, hushed and muffled indoors, the hearth in the inn, drips in the crypt). The tracks are made in
  advance from a world's music sheet by a tool (Lyria through the Gemini key, as the old project did at $0.08 a
  track), about fourteen tracks for this act.
