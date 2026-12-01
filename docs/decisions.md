# Decisions: a System One for the world (Cloudflare Clef)

The DM (GLM) writes the story. A **decision model** makes the many small choices around it: what a townsperson
does next, whom a creature goes for, whether a player only asked to walk, how a person feels about the party, how
convincing an argument was. It never writes text: code lists the options, the model gives each a probability, code
rolls on them with the table's rng and carries the pick out through the usual checked stage calls. So rule 1 holds
by construction: the model can only choose among things the game already allows.

## 0. The owner's words (2026-11-17)

- "Start from Cloudflare, because it's something we do not have to set up on this machine. It's a cloud thing."
- "If it works well, I'm okay to stick with this and not look any further."
- His answers the same day: the free model ("Free local model"; Cloudflare's free daily allowance took its place,
  at his word above), townsfolk **silent**, a plain spoken walk **walks at once with no DM line**, critters **yes,
  free CC0 models only** (a kind with no free model is left out and said so).

The measured run is in section 9. The keys are `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN` in the owner's
environment (his `~/.zshrc`); the token never reaches a snapshot, a log line or a file in the repository.

## 1. The decider (`game/decide/`)

- **Models**: `clef-flash` (9B, ~40 ms on Cloudflare, 3,455 neurons per million input tokens) for the frequent,
  cheap townsfolk rounds; `clef` (27B, 21,818 neurons per million) for the rarer decisions that matter: player
  messages, creature turns, feelings, persuasion. Output tokens are free.
- **Call**: `POST https://api.cloudflare.com/client/v4/accounts/<account>/ai/run/@cf/cloudflare/<model>`,
  `Authorization: Bearer <token>`, body `{"model": "<model>", "state": <str|object>, "questions": {...}}`. Up to 64
  questions per request; a question id is letters, digits, `_ . -`. Types:
  - `choice`: `{"type": "choice", "instructions": "...", "criteria": {"<option id>": "<description>", ...}}`;
    answer `{"type": "choice", "choice": "<id>", "probabilities": {"<id>": p, ...}, "confidence": c}`.
  - `score`: `{"type": "score", "instructions": "...", "criteria": ["<lowest>", ..., "<highest>"]}`;
    answer `{"type": "score", "score": <float 0..n-1>, "legend": {"0": "..."}, "probabilities": {"0": p, ...}}`.
  - `noul` (yes/no) exists; use `choice` with two options unless the builder has checked the noul answer shape.
  - The reply is `{"result": {"model", "answers": {<id>: answer}, "usage": {"input_tokens", "output_tokens"}}, ...}`.
- **Interface**: `Decider.ask(model, state, questions) -> dict | None`: the answers by question id, or `None` when
  the decider is off, over its daily cap, or the call failed or took longer than 2 s (one try, logged, never
  raised). Every caller has a coded fallback for `None`, so a game without keys plays exactly as before.
- **Choosing**: `choose(answer, rng, floor=0.05) -> option id`: drop options under 5 %, renormalise, roll
  `rng.random()`. The table's injectable rng makes tests exact. A choice is never the top option by default: the
  roll is what makes people and creatures varied.
- **Daily cap** (a money path, kept on disk): neurons spent today (`input_tokens` x the model's rate), counted in
  one file for the whole Mac, whatever the root or the run: `DECIDE_USAGE` from the environment, else
  `~/.cache/ai-dm/decide-usage.json` (`{"day": "YYYY-MM-DD" UTC, "neurons": n}`; the writer makes the folder; tests
  pass a `tmp_path` file). Stop at **9,000** (the free allowance is 10,000 a day, reset 00:00 UTC). Over the cap every ask is `None` until the next UTC day. So nothing is ever
  billed, on the Free plan or the Paid one. One log line per call: model, questions, tokens, ms, neurons today.
- **Off**: no keys, or `DECIDE=off` in the environment -> no decider (`table.decider is None`).
- **Tests**: `FakeDecider(*answers)` pops scripted answer dicts (an exception in the list is raised as a failure ->
  `None`) and records each call, like `game/dm/fake.py`. No test calls the network.
- **Wiring**: `Config` reads the two keys; `game/__main__.py build` makes the decider; `Table(..., decider=None)`
  keeps it as `table.decider`; `Work` gives it to its `Stagehand` as `stage.decider` (a fork keeps it).

## 2. Townsfolk going about their day (silent)

- **Content**: an act person may have `life`, 2 to 6 activities:
  `{"do": "take a pie out of the oven", "at": "the oven", "emote": "cheer"}`. `at` (optional) is a named place,
  object or door of the person's zone, or a cell; without `at` the activity happens where the person is posted
  (their act `cell`). `emote` (optional) is one of `stagehand.EMOTES`. The content check refuses an `at` that does
  not resolve in the zone, one farther than 10 squares from the person's cell (posted people stay findable), and an
  unknown emote. Townsfolk of the act get lives: professor, mayor, granny, maple (Thimblewick); gilda, snikk,
  fizzwick, nubbin, huffington (Underburrow). Pages, foes and the companion do not.
- **Who lives now**: figures in the party's zone with a `life`, status `here`, standing, not following anyone.
- **When**: the ticker (`Table.tick`) asks `table.life` every tick; a round starts when the game is in play, there
  is no fight and no cutscene, the floor is open, the director has no job, no round is running, and 6 s have passed
  since the last round. A person's activity lasts 20 to 45 s (rng); only people whose activity ended are asked.
- **A round** (`game/table/life.py`): under the lock, a deep copy and the questions (one `choice` per person, its
  options the person's `do` words, instructions "What does <name> do next? Stay in character."; the state names the
  zone, each person's persona, what they are doing and for how long, the heroes near and the last two lines of the
  log). With no lock held, one `clef-flash` ask (on `None`: a uniform rng pick). Under the lock again, the
  conditions are checked once more (same generation, still in play, no fight, floor open, no job); then on a fresh
  Stagehand of the table's current game each pick is staged: a walk to `at` (a refused walk is skipped and logged),
  then its emote. Published with `table.publish(events, game)`: **the floor is never touched**, nobody waits.
- **When a hero comes near** (2 squares or less), the person stops their activity and turns to face that hero
  (`facing` changes, quiet state beat `face`); they go on once no hero is near.
- **Silent**: no line, no voice, no DM call. The DM's prompt is unchanged: posted people are where the board shows
  them, and the board is the truth.
- The round's thread is the table's, started by the ticker; tests call `life.round()` directly with a fake decider
  and a fake clock (no thread, no wall-clock asserts).

### 2a. Everyone else alive too (the owner, later the same evening)

"Maybe not only townsfolk would be able to move this slight movement, periodic walks, and general random bubble
conversations with no speech just for the world immersion, so that if enemies are standing in a group, they might be
chatting, might be walking around a little bit, doing something, so they look alive as much as possible."

- **Who**: every non-hero figure standing in the party's zone, not following anyone: townsfolk, foes standing in
  their group (Nib and Gorp), pages and creatures (Sprocket, Crumpet, the Wobbler). Never the companion, never a
  hero, never anyone in a fight. `"life": []` in the act opts a figure out (the Grand Pie: a mimic keeps still).
- **Default life** for a figure with no `life` list: look around (turn), shuffle to a free square within 2 of its
  `cell`, a fitting emote. A written `life` list adds to these.
- **Chat** (changed 2026-11-18; the owner: "Chat bubbles with no chat within them are just nonsense. If we don't
  prepare, maybe short conversation snippets or just some other type of words or text like that, the guys can say
  it doesn't mean anything then."): chats are **short written exchanges**, shown word by word in speech bubbles,
  never voiced. An act person may have `chats`: exchanges it can start, each
  `{"with": "<person id>" | "anyone", "lines": ["<starter>", "<partner>", "<starter>", ...]}` (2 to 4
  lines, each at most 60 characters, in both speakers' own voices). When a partner it fits stands within 3 squares
  and both are living and seen, "chat with <name>: '<first line>'" is one more option for the decider; the pick
  turns both to face each other and plays the cue `chat` `{who, with, lines}`: each line in turn in a bubble over
  its speaker, for a time that fits its length. An exchange is not offered again to that figure for 10 minutes. A
  figure with no fitting exchange does not chat (no empty bubbles). The content check refuses a line over 60
  characters and any capitalised name the DM's lint would refuse (a person of the act, a place of the zone, a
  kind of the catalogue are fine). Written for: Nib and Gorp; Snikk, Fizzwick and Nubbin at the toll gate; the
  townsfolk with `"anyone"` exchanges for whoever stands near.
- **Only what the party sees costs anything** (the owner: "If they don't have presence in the game, then it must
  not waste my quota."): a figure lives, and is put in a question, only while at least one hero sees its square now
  (the same sight as the fog's `seen`; a figure inside a building no hero is in is out of sight). Everyone else stays
  exactly as they are: no ask, no change, no beat. No round runs while no player's screen is online, and a round
  with nobody to ask makes no call at all.
- **The other one has a say** (the owner, 2026-11-18: "the character number one who wanted to talk to character two
  would say, 'Oh, he went somewhere else, I guess.' And or character number two who the interactions was aimed at
  would say, 'Oh, I have no time for this, I have to do something else'"): a picked chat is an **invite**. In the
  same round a second, small `clef-flash` ask lets the partner answer from its own persona and what it is doing:
  `join` (the exchange plays as above), `brush off` (the partner's bubble shows one of its `brushoffs` lines and it
  goes on with its own activity; the starter answers with one of its `snubbed` lines and a fitting emote) or
  `walk away` (the partner's own next activity, a walk; the starter, once it turns and finds nobody, shows a
  `snubbed` line). If the partner has already gone (out of range, out of sight, busy) when the chat would play, the
  starter shows a `snubbed` line instead of silence. Act people may have `brushoffs` and `snubbed`: lists of lines
  (at most 60 characters, checked like `chats`). A figure with no fitting line only plays an emote: never an empty
  bubble. One line plays as the cue `chat` with `lines` of one line and no `with`, or as its own small cue: the
  builder decides and writes it in the contracts.
- **Foes stay put enough**: a hostile's walks stay within 2 squares of its `cell`. If, after a round, a hostile
  group now sees a hero, the party is noticed exactly as after a hero's move (a talk first or a fight).

## 3. Creature choices in a fight

- In `creatures.turn` (the director's job thread, no lock), before `tactics.plan`, code lists what this creature
  can do this turn: attack each standing hero it can strike from where it stands or after its move (the plan's own
  reach rules). A content flee rule is the story's and always runs as written, never asked (the lead's playthrough,
  2026-11-18: Gorp chose to fight on and never fled down the well, the beat that leads to the Underburrow). One
  option -> no ask.
- One `clef` ask: state = the creature's name, kind, persona (act person) or the kind's tip, hit points, friends
  still standing, and each hero (name, hp of max, distance, beside one of its friends). Criteria
  `{"<hero id>": "attack <Name> (<hp> of <max> hp, <n> squares away[, beside your friend])", "flee": "run away"}`.
- `tactics.plan(game, content, creature_id, prefer=None)`: `prefer` is the picked hero id (it becomes the target
  when it can be struck this turn, else the plan's own pick) or `"fight"` (the flee rule is passed over this turn).
  `None` keeps today's plan exactly.
- The dice, damage and the narration path (`telling.creature_turns`) do not change.

## 4. Sorting a player's message before the DM

- In `jobs.player_says`, before `work.answer` (director thread, no lock, floor already closed), one `clef` ask with
  two questions:
  - `doing`: `{"walk": "only move to a place or person, nothing more", "pass": "end their turn or do nothing",
    "other": "anything else: talk, attack, use, take, look, search, cast, or more than one thing"}`
  - `where`: one option per named place, door and object of the zone and per figure standing here (ids `p0`...),
    plus `"none": "no place: the player is not going anywhere"`.
- **Walk**: `doing` is `walk` at 0.90 or more and `where` names a place (not `none`) at 0.70 or more -> the hero
  walks there exactly as a click walk does (`stage.walk(hero, goal, dash=True)`, then what `after_move` does:
  notice, a due meeting, settle). No DM line. A refused walk falls through to the DM.
- **Pass**: only in a fight on this hero's turn, `doing` is `pass` at 0.90 or more -> the turn ends as
  `commands.say` does for pass words, then the creatures go. (The word list in `game/table/passing.py` still runs
  first, in the command.)
- Anything else, or `None`: the DM answers as today. Thresholds are on the probabilities, not on the roll: sorting
  is the one place the decision is not rolled.
- LESSONS O6 (word matching once walked the party to the bakery): the walk only happens on a confident pick from
  the zone's own named list, for the speaking hero only.

## 5. How people feel about the party

- New figure field `feels`: `null` (has formed no view) or 0..4: 0 hates, 1 dislikes, 2 neutral, 3 likes, 4 loves
  the party. In the state, the save and the snapshot.
- After every `player_says` answer: each non-hero figure that spoke a line in the answer, or that the player's
  words name, is asked about in one `clef` ask (one `score` question each, criteria
  `["hates the heroes", "dislikes the heroes", "neutral", "likes the heroes", "loves the heroes"]`; state: persona,
  the view before, the player's words, the answer's lines). New value = the rounded score, **moved at most one step
  from the old value** (null counts as 2): one sentence never turns hate into love. Quiet state beat `feels`.
- The DM's prompt shows each person's view in the people rows ("Maple feels: likes the party"); the hover hint on a
  person shows it in plain words ("likes you") once it is not null.

## 6. Persuasion: how convincing the argument was

- `Work.answer` puts the player's words on the stage (`stage.said`, kept by a fork) for the answer it runs.
- In `stage_check`, when the skill is persuasion, deception or intimidation and `stage.said` is set: one `clef`
  ask, a `score` question "How convincing is what <hero> said, for this: <why>?" with criteria
  `["weak", "fair", "strong"]`. A score of 1.5 or more gives **advantage**, with the note "a convincing argument" on
  the roll. Nothing else changes; a weak argument is not punished.

## 7. Critters (decoration, no model)

- Rats, frogs, butterflies and crows that live on the board, drawn and moved by each screen. They are not figures:
  no state, no hover, never block a square, never in the DM's BOARD rows. Every screen places them from the same
  seed (the game id and the zone) and moves them with seeded randomness, so both screens show the same critters
  where it matters; small differences in a wing beat are fine.
- **Content**: `content/catalog/critters.json` `{"<kind>": {"file": "art/vendor/<pack>/<file>.glb", "size": <m>,
  "moves": "fly" | "hop" | "scurry", "on": [<ground legend names>]}}`; a zone may list
  `"critters": {"<kind>": <count>}`. The content check refuses a kind that is not in the catalogue or a file that
  is missing (rule 2). Only CC0 models (skill `adopting-free-asset-packs`, `docs/CREDITS.md`); a kind with no free
  model is not in the catalogue.
- **Life**: butterflies drift over grass and flowers, crows walk and peck and fly off to land elsewhere, frogs sit
  and hop near water, rats scurry along walls, barrels and crates. Within 3 squares of a hero each one flees its own
  way (a rat runs for cover, a crow flies off, a frog hops away, a butterfly drifts higher). They hide in a fight.
- **The DM**: a critter kind a zone lists counts as shown for the lint (`game/dm/words_living.py`): "a crow caws
  from the roof" is allowed in a zone that lists crows.

## 8. Packages (at most two agents at once)

| round | agent | owns |
|---|---|---|
| 1 | decide + life | `game/decide/`, config and wiring, `game/table/life.py`, the ticker hook, `face` quiet beat, `life` in the act and its check, tests |
| 1 | critters | `content/catalog/critters.json`, zone `critters`, its check, `web/js/board/critters*.js`, the lint word rule, CC0 models, CREDITS |
| 2 | creatures | `creatures.turn`, `tactics.plan(prefer=)`, tests |
| 2 | sorting + feelings + persuasion | `jobs.player_says`, `Work.answer` (`said`), `feels` (state, save, snapshot, prompt, hover, quiet beat), `stage_check`, tests |
| 3 | review | an independent read of the whole diff and the checks |

## 9. Measured before the build (2026-11-17, from the owner's Mac)

24 game decisions (6 townsfolk, 5 creature, 8 message sorting, 1 destination, 2 feelings, 2 persuasion), each with
the answers a sensible game master accepts (scratch script, not kept):

| model | right | per request (round trip) |
|---|---|---|
| Cloudflare `clef` | 22/24 | median 348 ms; 22 requests/s at 8 in flight |
| Cloudflare `clef-flash` | 20/24 | median 378 ms; 11 questions in one request 446 ms |
| GLiNER2.5-Decide (local CPU) | 17/24 | 260 ms |

Destination over all 73 named places of Thimblewick, `clef`: "I walk to the old well" walk 0.98, the old well 0.93;
"please could you take me to the mayor" walk 0.97, the mayor 0.78; "go to the big fire where the smith works" walk
0.97 but no place over 0.08 (so the DM answers); "I walk to the well and look down into it" other 0.78; "I pass"
pass 0.99. The whole test run used about 1 % of one day's free neurons.

## 10. Where the work stopped (2026-11-18 00:30, the owner closed the machine)

The owner asked to save everything and stop. Both round-1 agents were stopped mid-work; their servers, screens, the
the test machine proxy they started and the SSH link were closed. `make check` was green at the stop (pytest 2026 passed,
node 1210 passed, lint clean) and everything was committed as one checkpoint.

**Round 1, decider and life (code and tests written; the on-screen check was under way, not finished)**
- `game/decide/` (decider, send, usage cap, choose, fake), wired through Config, `__main__`, Table, Work and the
  Stagehand. Notes and the interface for the next packages: `docs/notes/decisions.md`.
- Ambient life (sections 2 and 2a): `game/table/life.py`, `life_options.py`, `life_stage.py`, `life_places.py`,
  `brief.py`; `life` lists in the act (the Grand Pie opted out with `"life": []`), the `life` content check, the
  `life_noticed` job, the `chat` cue and its symbol bubbles on the board (`web/js/board/figures/cue-chat.js`,
  `chat-bubbles.js`, `bubbles.js`). The rules "only figures a hero sees now" and "no round with no screen online"
  are in the code; their numbers on a live game (calls and neurons per idle minute) were not measured yet.
- Screenshots so far: `recordings/decisions/01-well-lane-{host,guest}.png` (recordings/ is git-ignored).

**Round 1, critters (code and tests written; close-ups of rats taken, the two-screen check not finished)**
- Rat and frog only, at the owner's word ("stop looking for critters the two we have are enough"): CC0 Quaternius
  models via Poly Pizza in `art/vendor/polypizza-quaternius-animals/` (git-ignored, in the main checkout's art/).
  Butterflies and crows are left out. `content/catalog/critters.json`, zone `critters`, `game/content/critters.py`,
  `check_critters.py`, the lint rule (`game/dm/scene.py`), `web/js/board/critters/`, `web/js/ui/board-critters.js`.
- Not yet done: `docs/notes/critters.md`, the CREDITS entry for the pack (check `docs/CREDITS.md`), the look on two
  screens (scatter from heroes, hidden in a fight, both screens alike). Screenshots: `recordings/critters/`.

**Round 1 finished (2026-11-18 morning, one agent, port 8820, two screens on the test machine)**
- Seen on two screens: townsfolk (the Mayor, Maple, the Professor) walk between their places and emote; Nib and
  Gorp emote, shuffle and chat in symbol bubbles (the same symbols in the same order on both screens); a hero
  beside the Mayor makes her stop and face him; the same cells and facings on both screens at every sample.
  Shots: `recordings/decisions/` (02 to 07, 14). Critters: placed and moving alike on both screens, a rat flees
  the same way on both, all hidden in the fight and back after it; shots `recordings/critters/` (05 to 12).
- Measured: about 4 to 6 neurons a minute with two figures in sight (7 or 8 calls in 3 idle minutes, 12 to 18
  neurons); 0 calls in 3 idle minutes with nobody in sight; with every screen closed, one round at most in the
  first half minute (the 10 s reconnect grace) and none after. The run used 111.5 neurons of the 9,000 cap.
- Fixed, test first: a written activity whose place the party cannot see is not offered (the Mayor walked into the
  dark and froze there); what a figure just did is not offered again at once; ambient cues never move the camera
  (`web/js/ui/framing.js`); critters count a hero at the middle of its square and keep their haunt, so two screens
  that play a walk a moment apart choose the same flight and meet again after it. `dm.critters()` says `shown`.
- Written: `docs/CREDITS.md` "Critters (CC0)", `docs/notes/critters.md`, `docs/notes/decisions.md` (decisions
  10 to 12, the two-screen look, the cost table).
- Left for the lead: `docs/contracts.md` should name `chat` in the cue list and say that a cue with
  `"ambient": true` (life) does not hold the beat queue and never moves the camera.

**Round 2, sorting, feelings and persuasion (2026-11-18, one agent, port 8824, two screens on the test machine)**
- Built test first as sections 4 to 6 say: `game/table/sorting.py`, `feelings.py`, `persuasion.py`, `feels` in the
  state and snapshot, the FEELINGS part of the turn prompt, the quiet `feels` beat, the hover line "likes you".
- Seen on two screens: "I walk to the old well" walked at once with no DM line; "...and look down into it" went to
  the DM; "take me to the mayor" walked to her; kind words to Maple raised her to "likes you" on both hovers; a
  persuasion roll in a fight had advantage and "a convincing argument". Decisions 13 to 20, shots and costs:
  `docs/notes/decisions.md`. About 15 to 40 neurons a player message.

**Round 2, chats with words and creature choices (2026-11-18, one agent, port 8820, two screens on the test machine)**
- Chats (section 2a) are written exchanges: `chats` in the act for Nib and Gorp, Snikk, Fizzwick and Nubbin, and
  "anyone" exchanges for the Professor, the Mayor, Granny, Maple, Gilda and Huffington; the content check
  `game/content/check_chats.py`; the decider picks an exchange (no mood question any more); the board shows each
  line over its speaker, word by word, for a time that fits its length. Seen on two screens: Nib and Gorp trading
  their lines, the same line on both screens at the same moment (`recordings/round2-chats/`).
- Creature choices (section 3): `tactics.choices`, `tactics.plan(..., prefer=)`, `game/table/creature_mind.py`;
  seen in a fight at Well Lane: the server log shows each ask and its pick (Gorp, left alone, was offered "flee"
  and picked to fight on).
- The other one has a say (section 2a): a picked chat is an invite; the partner joins, brushes it off or walks
  away (a second small ask); `brushoffs` and `snubbed` lines in the act, checked like `chats`. Seen on two screens:
  Gorp's invite, Nib's brush-off and Gorp's snub at Well Lane. Decisions C1 to C17: `docs/notes/decisions.md`.

**Next, in order**
1. Round 2 (section 8) is built.
2. An independent review of the whole diff, the fixes, the lead's two-screen game, `make check`, commits.
The estimate at the stop: about 2.5 hours of work left.
