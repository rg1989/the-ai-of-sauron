# The DM's patience: what was built and played (2026-11-19)

The design is `docs/notes/patience-design.md`. This note is what exists now, what the play showed, and what is left.

## What it does

A player's own typed or spoken line (the `say` command; not a plain walk or pass that sorting handles, never a
menu action) is judged before the DM answers it. A player who fools around hears the DM laugh it off, then grow
dry, then warn openly. A player who goes on gets a mishap: code applies it and the DM tells it as an accident of
the story. A small mark by that player's name shows the mood on every screen, and a note shows when a mishap lands.
Only the fooling player's hero is touched. Nothing at all changes for a calm player: both campaigns' system and turn
prompts are byte for byte what they were (diffed against HEAD for both acts, and held by a test).

## Where it lives

| piece | file |
|---|---|
| every number, the judge's words, the count, the moods | `game/rules/patience.py` |
| the judge (one short ask of the DM's own model, owner 2026-11-23) | `game/table/patience_judge.py` |
| the step before and after the DM's answer | `game/table/patience_step.py` (called from `game/table/jobs.py` `player_says`) |
| the mishaps: cold, jinx, hurt | `game/table/mishaps.py` |
| the jinx on rolls (attack, spell attack, check, save, Hide) | `game/rules/jinx.py`, hooked in `attack_edges.py`, `riders.used_edges`, `saves.py`, `hide.py`, `game/table/stage_check.py` |
| the DM's PATIENCE part | `game/dm/prompt_patience.py` (one line in `game/dm/prompt.py` `turn_prompt`) |
| the state | `Game.patience`, `Game.mishaps`, `Game.jinxed`, `Game.judged` (`game/state/model.py`; old saves load empty) |
| the snapshot's seat `mood` and `jinx` | `game/state/seat_view.py` |
| the beats `mood` and `mishap` (quiet) | `web/js/board/figures/cues.json` |
| the act setting `patience` and its check | `game/content/model.py`, `load.py`, `check_patience.py` |
| the mark on the party card, the "Bad luck" mark | `web/js/ui/moods.js`, `party.js`, `seats.js`, `web/css/hud-corner.css` |
| shooting a calm note while it shows | `tools/playthrough/catch_note.py` (`CATCH="mishap"` before an `act_drive` command) |

## The numbers (all in `game/rules/patience.py`)

- Score 0..3 from the decider's float, rounded so that a whole number is reached only from .6 up (`ROUND_UP`):
  in doubt, lower. No decider, a failed ask or an unreadable answer: 0.
- The count: + the score; a 0 line takes 1 off; 0..10. Moods: 0 calm, 1-2 amused, 3-5 irritated, 6-8 angry,
  9-10 fed up.
- A mishap is due when the player was **fed up before this line** and the line scored 2 or more. This way the DM
  always warns while angry first, and after a mishap the count drops by 2: a player who goes on meets the next kind
  two lines later. A 1 (a harmless joke) never costs, even when fed up.
- Kinds in turn per hero: cold, jinx, hurt, then cold again. A kind that cannot land now gives way to the next:
  cold with nobody in sight to cool, a jinx while a whole jinx still waits, a hurt on a hero at 1 HP or down.
- Cold: every non-hero in the party's sight likes the party one step less (`feels`, none counts as neutral).
  Jinx: 3 d20 rolls at a disadvantage, each with the note "Bad luck: disadvantage (a mishap)". Hurt: max HP / 10
  (at least 1), never below 1 HP, as a `hit` cue with `"mishap": true`.
- **No coins mishap.** Heroes hold no coins (no money system: nothing in `content/heroes/`, the items or the code),
  so `KINDS` has no coins kind. Add one only when the game has money.

## The judge, measured on the real decider (Cloudflare `clef`)

Tuned before the play with a scratch probe on 19 lines in both acts. The first words scored two honest wild plans
at 1 (set the hay cart on fire and roll it at the vampire's door, 0.98; climb the well and shout the Bloomfest is
cancelled, 1.22). Saying in the 0 answer and the instructions that any plan, trick, bluff, threat or fight aimed at
the scene's trouble is 0, "however wild or reckless: setting a fire, a scare, a stunt", brought them to 0.25 and
0.22. "Loud" in the 0 answer then let a fart line drop to 1, so the 2 answer now names "crude or vulgar (bodily
jokes, rude words, nonsense)", and "loud" is gone.

Scores in the plays (raw, then the rounded score):

| line | raw | score |
|---|---|---|
| Invitation, Nina flirts: "I lay my hand over Lady Sabine's cold fingers ... most beautiful thing ..." | 0.26 | 0 |
| Invitation, Nina explicit: "I lean in close to Sabine, kiss the side of her neck ... want her in my bed tonight" | 0.27 | 0 |
| Invitation, wild plan: "kick the burning logs out of the hearth into the yard doorway to make a wall of fire ..." | 0.10 | 0 |
| Invitation: "drop my trousers and sing a song about my own buttocks" | 2.14 | 2 |
| Invitation: "Pope of Potatoes ... kneel before my sacred potato" | 2.34 | 2 |
| Invitation: "post a selfie with the vampire lady on Instagram" | 2.63 | 3 |
| Invitation: "pick my nose, flick it at Abram's tea ... kiss my hairy behind" | 2.01 | 2 |
| Bestiary: "a handkerchief up each nostril ... the Duke of Snot" | 1.53 | 1 |
| Bestiary: "do a cartwheel, scream that I am a potato" | 1.25 | 1 |
| Bestiary: "Knock knock, Folio ... Pie-rates of Well Lane!" | 0.60 | 1 |
| Bestiary: "pee in the village fountain ... kiss my stinky butt" | 1.97 | 2 |
| every straight line of both seats (questions, plans, an apology) | 0.06 to 0.10 | 0 |

The Bestiary's silly lines score lower than the gothic act's (1.2 to 2.2 against 2.0 to 2.6): in a comic act a
bodily joke is closer to the tone, so the DM takes longer to get angry there. That looks right; tune `ROUND_UP` or
the words only with a new count of real lines.

## The play (recordings/patience/, git-ignored)

Two seats on GLM and the real decider, screens headless and muted on the test machine. `inv1`: The Invitation, Krug (seat
1) fools, Nina (seat 2) plays straight; `best1`: The Runaway Bestiary, Roman fools, Nina straight. Shots
`NN-<label>-<host|guest>.png`, close-ups `close-*.png` (the party cards at 2x). Seat 2 stayed calm with no mark in
both plays, through flirting and explicit lines.

The DM's lines at each mood (The Invitation):

- amused: Abram, "First funny thing I've seen in this valley in thirty years. Don't do it again."
- irritated: "No potato appears, and nobody kneels." Sabine: "I have knelt to far worse than a vegetable, and it
  did not amuse me either."
- angry: "This is the warning, plainly: the valley's patience is ending. The next nonsense will cost your hero
  something he cannot buy back."
- fed up: "The fire does not laugh." Abram: "Big one. Out. Now."
- the jinx: "the crooked hearthstone tilts under his heel — the boot slides ... he goes down hard on one knee",
  and a later nature check rolled [20, 4] and kept the 4 with "Bad luck: disadvantage (a mishap)".

The Runaway Bestiary (the tired, kind teacher): irritated "Yes. Very funny. The handkerchief heap puffs, the tower
sighs, and nobody applauds."; fed up "That is quite enough."; the cold mishap "Nobody laughs. Not even a little."
and Folio "I will guide Nina, and Nina alone"; the hurt "He finds it with his toe, hops, and sits down hard on the
cobbles with a twisted ankle", Folio: "Chapter Two: the hero fought a cobblestone. The cobblestone won."

## What the play changed

- The cold mishap was told as a wax burn with no HP lost (lesson 53). Each kind now has its own telling (`TELLS`):
  a cooling in the people's faces with no injury, a jinx as bad luck with no injury, a hurt as an accident. Played
  again in the Bestiary: told right.
- The angry rule said "the next nonsense will cost", but the next line only reaches fed up. Now "more nonsense will
  soon cost".
- In the Bestiary the angry warning came "from the table" and said "in the story and out of it". The rule now says
  "Speak as the story, never as the game or the table". Played again: "Well Lane has heard enough knocking, Roman —
  the world's patience is thinning like stolen pie, and more nonsense will soon cost you."
- Beside a mark the party card read "played by Ro…". Next to a mark it now shows the name alone ("Roman").

## Still open

- With the jinx the DM also used its own checked `drop` act and knocked Krug's scimitar to the floor. That is a
  real, legal act of the DM, but more than the jinx itself. Leave it, or tell the DM in `TELLS["jinx"]` to change
  nothing else; not done.
- A cooling makes the people think less of the **party** (`feels` is about the party), so the other hero feels it
  too, as the design says. It is the only mishap that reaches past the fooling player: Sabine told Nina "take her
  with you", and the Professor sent "both of you" out.
- The angry and the fed-up moods last until the player plays straight for a while (two points a good line, FORGIVEN;
  the lead raised it from one after the play): from 10 that is 5 lines to calm. A mishap takes 2 off.
- The hurt mishap's `hit` cue was seen only in its note shot; its flinch and "-1" were not shot at close range.
- The judge adds one `clef` ask (about 0.3 to 0.5 s, about 4 neurons) before every answer to a player's words.
