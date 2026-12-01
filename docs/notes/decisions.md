# The decider and life: notes

Round 1 of docs/decisions.md (sections 1, 2, 2a and 8): the decider client and the world going silently about its
day. Files: `game/decide/` (`decider.py`, `send.py`, `usage.py`, `choose.py`, `fake.py`), `game/table/life.py`
(the rounds), `life_options.py` (who lives, the options, the questions, the state), `life_stage.py` (the picks on a
Stagehand), `life_places.py` (an `at` to a cell), `game/content/check_life.py`, `game/table/brief.py` (moved out of
table.py to keep it under 300 lines). Board: `web/js/board/figures/{cue-chat,chat-bubbles,bubbles}.js`, the
`chat` cue and ambient cues in `cues.js`, `cue-rules.js`, `index.js`. Tests: `tests/decide/`,
`tests/table/test_life_{round,world,wiring}.py` (+ `life_tables.py`), `tests/content/test_life_check.py`,
`tests/js/figures-chat.test.mjs`.

## The decider, for the next packages

```python
decider = table.decider            # None when off (no keys, DECIDE=off): every caller falls back to code
decider = work.stage.decider       # a job's stage has it; stage.fork() keeps it
answers = decider.ask("clef", state, {"q1": {"type": "choice", "instructions": "...",
                                              "criteria": {"a0": "...", "a1": "..."}}})
# -> {"q1": {"type": "choice", "choice": "a0", "probabilities": {...}, "confidence": c}} or None
from game.decide.choose import choose
pick = choose(answers["q1"], table.rng)   # drop < 5 %, renormalise, roll; None for a broken answer
from game.decide.fake import FakeDecider  # tests: FakeDecider(answers1, RuntimeError(), ...); .calls
```

- `ask` never raises; None when over the cap (9,000 neurons a UTC day), on any failure or after 2 s. It logs one
  line a call: `decide <model>: N questions, T tokens in, M ms, X neurons today`. A slow answer (> 2 s) still
  counts its neurons. The token never reaches a log line, a repr (Config and Decider hide it) or a file.
- The count: `DECIDE_USAGE`, else `~/.cache/ai-dm/decide-usage.json`, read on every call (other runs count),
  written atomically; a disk that refuses keeps the count in memory. No file lock between two processes: two runs
  writing in the same instant may lose one call's neurons (a few neurons; the cap sits 1,000 under the allowance).
- Measured live (2026-11-18, this Mac): one `clef-flash` request of 2 questions, 299 tokens in, 633 ms, 1.0 neuron.
  In a game: 1 to 4 questions, 525 to 936 tokens in, 200 to 770 ms, about 2 to 3 neurons a request.

## How life runs

- `Table.tick` (under the lock, every 0.5 s) calls `table.life.tick()`: nothing unless there is a decider, the
  game is in play, no fight, no cutscene, the floor open, the director idle and a screen online. Then `face()`: a
  living figure with a standing hero within 2 squares turns to them (quiet state beat `face`) and stops its
  activity. Then, at most every 6 s, `prepare()` (under the lock): the living figures whose activity ended (20 to
  45 s) and no hero beside them. Nobody: no call. Else a thread runs `ask` (no lock) and `apply` (the lock again,
  every condition checked again, a fresh Stagehand of the table's game, `table.publish`; the floor is not touched).
- Living = not a hero, not following anyone, not the companion, standing, not `"life": []`, and in the party's
  sight now (`sight.in_sight`: a figure in a roofed building no hero is in is out of it). Figures out of sight do
  nothing and cost nothing.
- Options: the written `life` (walk to `at`, else home, then the emote), then the idle three ("look around": a
  random facing, beat `face`; "shuffle a step or two": a free square within 2 of home; an emote: `think` for a
  person, `laugh` for a foe, `jump` for a creature), then "turn to <name> and have a quick word with them" (measured: Clef gave it 0.06 to 0.29 against 0.04 to 0.10 for "chat with <name>") for each living figure within 3
  squares (the nearest 3). A figure with a chat option also gets a mood question (`<id>.mood`).
- Staged in this order: turns, every walk at once (one walk beat), chats, emotes. A walk ends on a free square near
  its goal within 13 squares of home (a foe: 2). Two who chat do nothing else that round; the one chatted to is
  busy 6 s.
- After a round, a hostile group that sees a hero is noticed: `table.run("life_noticed")` (jobs.py: `watch_now`,
  then `settle`), exactly as after a hero's move.

## Decisions taken

1. **No decider, no life.** "A game without keys plays exactly as before": life runs only with a decider; a failed
   or capped ask is a uniform pick (with the table's rng). Existing tests and seeded dice are untouched.
2. **Ambient cues** (differs from docs/contracts.md, the lead's file): life's `walk`, `emote` and `chat` cue beats
   carry `"ambient": true`, and the board plays them without holding the beat queue (`cues.js play`); when one
   ends, its figures take the newest state (`board.catchUp`). Without it every townsperson's emote (2.4 to 7 s) and
   walk held the queue, and a hero's own walk waited behind them. Contract line to add: "a cue beat with
   `ambient: true` (life) plays on while the next beats play".
3. **`face` is also "look around"**: the quiet beat `face` means only a facing changed, for a hero beside it or a
   look around.
4. **The chat bubbles' symbols**: cheerful `! ♪ ^_^ ♥ … !!`, arguing `! #@! ?! !! ✗ …`, secretive `… ‥ ? !`,
   curious `? ?? ! … ?!`, 4 to 6 bubbles in turns over 4 s, seeded by the beat's `seq` (the same on both screens).
5. **A foe's written `at`** must be within 2 squares of its cell (the check says so); everyone else's within 10.
6. **Written lives** for nib and gorp (two each) and `"life": []` for the Grand Pie; Sprocket, Crumpet and the
   Wobbler have the idle life. The companion may not have a `life` (the check refuses it).
7. **A figure that is not in the act** (a spawned one) lives from where life first saw it.
8. **Thread per round**, started by the ticker, never more than one at a time (`life.running`).
9. **A shuffle stays in view**: it picks a square the party sees when there is one (seen live: Gorp shuffled two
   squares out of sight and, being unseen, never came back, so Nib had nobody to chat with).
10. **Only places the party sees are offered** (`options_of(..., seen)`). Seen live: from R16 the Mayor walked to
    the notice board (AD13, 12 squares off, in the dark) and, out of sight, never came back. A written activity
    whose place is not on a square the party sees is left out of that round's options (the idle life stays).
11. **What a figure just did is not offered again at once** (`Life._not_again`). Seen live: Clef gave the
    Professor "sneeze into a hankie" three rounds running.
12. **Ambient cues never move the camera** (`web/js/ui/framing.js`: a cue with `ambient` aims nowhere). Seen live:
    the Mayor's walk to the notice board pulled both cameras off the party.

## Seen on two screens (2026-11-18, game g-20261118-100728, port 8820, screens on the test machine)

- Nib and Gorp at Well Lane (heroes at K18/L18): word-free chats on both screens with the same symbols in the same
  order (host and guest both `‥ … … … ? ?`), emotes and a shuffle (`nib shuffle a step or two`); the thieves noticed Roman when he walked up to K18 again
  and the fight began (critters hid, no life round ran until it ended). `recordings/decisions/02-well-lane-*.png`,
  `03-chat-{1,2}-{host,guest}.png`.
- The Mayor and Maple by the square: the Mayor walked between her stage and the notice board, Maple to the statue
  and back, both screens the same cells and facings at every sample (`06-square-*.png`). Roman walked up beside
  the Mayor: she turned to face him (facing 45, `facing(V17, X16)`) on both screens and was not asked again while
  he stood there (`07-mayor-faces-roman-{host,guest}.png`).
- The Professor in the tower is asked while the party is in the tower and the figures inside are seen.

## Cost, measured (clef-flash, the day's count in ~/.cache/ai-dm/decide-usage.json)

| 3 idle minutes | calls | tokens in | neurons |
|---|---|---|---|
| Mayor and Maple in sight (10:17:51 to 10:20:57) | 7 | 3,529 | 12.2 |
| Nib and Gorp in sight (10:08:53 to 10:11:53) | 8 | 5,194 | 17.9 |
| nobody but the party in sight (10:12:16 to 10:15:33) | 0 | 0 | 0 |
| nobody but the party in sight, after the fight (10:42:49 to 10:45:49) | 0 | 0 | 0 |
| both screens closed, the Mayor in sight (10:23:26 to 10:25:56) | 1, 4 s after the close, then 0 | 448 | 1.6 |
| both screens closed (they closed themselves about 10:48:25), Mayor and Maple in sight, to 10:51:38 | 1 at 10:48:56, then 0 | 683 | 2.4 |
| Mayor and Maple in sight, all three fixes live (10:54:28 to 10:57:27) | 7 | 3,716 | 12.8 |

About 4 to 6 neurons a minute with two figures in sight: 9,000 a day would last about 30 hours of such play.
Each call 1 or 2 questions (4 when a chat adds mood questions), 380 to 950 tokens, 170 to 1,140 ms. A round
can still run up to about half a minute after the last screen closes: a player counts as online for 10 s
(`clients.GRACE`, so a reload keeps the seat) after the server sees the stream end, which can take up to a ping
(15 s). After that, none. All of this run used 111.5 neurons of the 9,000 cap (the count began the UTC day at 0).

## Round 2: chats with words and creature choices (2026-11-18)

Files: `game/table/life_chats.py` (which exchanges a figure may start, `chat_seconds`), `life_options.py`,
`life_stage.py`, `life.py`; `Person.chats` (`game/content/model.py`, `load.py build_chats`),
`game/content/check_chats.py` (registered in `check.py`); the `chats` lists in the act; board
`web/js/board/figures/{chat-bubbles,cue-chat,bubbles}.js`. Creatures: `game/rules/tactics.py` (`choices`,
`plan(..., prefer=)`), `game/table/creature_mind.py` (the ask), `game/table/creatures.py` (`_plan`). Tests:
`tests/table/test_life_chats.py`, `tests/content/test_chats.py`, `tests/js/figures-chat.test.mjs`,
`tests/rules/test_tactics_prefer.py`, `tests/table/test_creature_mind.py`.

### Chats: decisions

C1. **The mood question is gone.** The words come from the content, so the decider only picks the exchange (one
    option "chat with <name>: '<first line>'" per fitting exchange). One question less per round.
C2. **At most two chat options a round** (`life_chats.OFFERED`), the first fresh ones in the act's order; the
    played ones rest 10 minutes (`AGAIN`), so the next ones come up in turn. Without the cap Nib's six exchanges
    would be six of eleven options and he would do nothing but talk.
C3. **"anyone" fits** the nearest living figure within 3 squares that chats (a person of the act with `chats`, or
    any figure of kind `person`) and is on the same side of a fight (a foe with foes, the rest with the rest): the
    Mayor does not chat with a pie thief, and Sprocket, the Wobbler and Crumpet (who cannot talk) are nobody's
    partner. The partner's lines of an "anyone" exchange are written to fit anyone.
C4. **A figure in an exchange is not chatted to** until it ends (`Life.talking`); both are busy for its length
    (`chat_seconds`, the board's timing mirrored: 1 s + 60 ms a character, 1.8 to 4.8 s a line, 0.3 s between)
    plus 1 s.
C5. **The bubble** holds one line, at most 210 px wide, 14 px bold, the words laid out whole and shown one by one
    over the first third of its time (the bubble does not grow), then held, then faded. A chat beat with no
    `lines` is an error on the board (never empty bubbles).
C6. **The content check mirrors the lint's name rule** (`game/dm/lint_names.py`): a capital inside a sentence must
    be a person of the act, a place of a zone, a catalogue word or a title of the act's text; a sentence's first
    word only when used as a name ("Bob says", "Bob, the ...", "Bob the kobold"). It caught "Sir Crumbly" (Maple
    naming a pie) at once. Chats are not part of `act_text`, so a chat never allows its own names.
C7. **Who has exchanges**: Nib (6, with Gorp), Gorp (3, with Nib), Snikk (4: Fizzwick, Nubbin), Fizzwick (3),
    Nubbin (2 + 1 "anyone"), and "anyone" exchanges for the Professor, the Mayor, Granny, Maple, Gilda and
    Huffington (1 to 3 each). The companion and the Grand Pie may not have any (the check refuses them).

### Invites: the other one has a say (decisions)

C13. **A round with an invite is four steps**: `prepare` (lock), `ask` (no lock), `pick` (lock: the roll, and the
     invited partners' questions), `reply` (no lock: one `clef-flash` ask, one choice `<partner>.reply` each with
     `join` / `brush` / `away`, only when a chat was picked), `stage` (lock). `apply(plan, answers, replies=None)`
     is pick and stage at once (the tests' way; no reply is a join). Files: `life_invites.py` (questions, replies,
     what is said), `life_stage_chat.py` (the chat staged, a walk-off square).
C14. **The partner's own pick waits for its answer**: dropped on join (as before), kept on a brush-off (it goes on
     with its day), replaced by a walk off on away (`Activity("away")`: a free square within 4 of it, out of the
     starter's 3, within its reach of home; a foe's 2). A walk off that cannot be made is a brush-off where it
     stands.
C15. **One cue for every outcome**: `chat`, with `by` (each line's speaker) and `emote` (the starter's, played with
     its last line) when the invite was turned down; no `with` when the partner walked off or was gone (nobody
     turns, the lines are the starter's). Brush: invite, brush-off, snub. Away: invite, snub (to where it stood).
     Gone: snub. A missing line is left out; no line at all is an `emote` cue alone; a partner with no brush-off
     line waves (`emote` wave). The snub emote is `angry` or `think` (rng).
C16. **An exchange tried rests 10 minutes whatever the answer**, so a brushed-off invite is not repeated at once.
C17. **`brushoffs` and `snubbed`** are written for everyone with `chats` (2 or 3 each) and checked by
     `check_chats.py` like chat lines; a figure may have them without `chats` (an "anyone" partner).

### Creatures: decisions

C8. **Its choices follow the plan's own reach rules**: the heroes it can strike from where it stands; only when
    nobody is in reach there, the heroes it can walk to and strike this turn; a posted creature only the ones in
    reach. So a creature never walks away from a hero beside it (no new opportunity attacks: the fight's numbers
    stay, LESSONS R10 and R28).
C9. **Options**: `{hero id: "attack <Name> (<hp> of <max> hp, <n> squares away[, beside your friend])"}`, plus
    `"flee": "run away"` only when its content flee rule fires and it has a way to run, plus
    `"fight": "stay and fight on"` when it may flee and no hero is in reach. One option or none: no ask.
C10. **`prefer`**: a hero id passes over the flee and is the target when it can be struck this turn (else the
    plan's own pick); `"fight"` passes over the flee; `"flee"` or None: today's plan exactly. `creatures.turn`
    calls `tactics.plan(game, content, cid)` with no `prefer` when there is no pick (older tests patch `plan` with
    three arguments).
C11. **The roll** is `choose` with the stage's rng (the table's), so with a decider the later dice differ from a run
    without one; without a decider nothing is drawn and every seeded test is unchanged.
C12. **Log**: `creature <id> asked (<options>): picked <id> (p <probability>)`, or `... no answer, its own plan`,
    on the `game.table.creatures` logger.

# Round 2: sorting, feelings, persuasion (docs/decisions.md sections 4 to 6)

Files: `game/table/sorting.py` (the ask, the thresholds, the walk on a fork), `game/table/feelings.py` (who is
asked, one step at most, the quiet beat), `game/table/persuasion.py` (the score ask for a check), the hooks in
`game/table/jobs.py` (`player_says`, `_sorted`), `game/table/director.py` (`Work.answer` sets `stage.said`),
`game/table/stagehand.py` (`said`, kept by `fork`), `game/table/stage_check.py`; `feels` in `game/state/model.py`
and `view.py` (the save needs nothing: `asdict` writes it, an old save loads None); the FEELINGS part of the turn
prompt (`game/dm/prompt.py`); `feels` in the quiet list (`web/js/board/figures/cues.json`); the hover line
(`web/js/ui/hover-text.js` `feelsWords`, `hover-label.js`, a `.feels` span in `web/index.html`, its style in
`web/css/hover.css`). Tests: `tests/table/test_sorting.py`, `test_feelings.py`, `test_persuasion.py` (with
`sorting_tables.py`: a fake that answers the sorting ask by a place's words), `tests/state/test_feels_saved.py`,
`tests/dm/test_dm_prompt_feels.py`, `tests/js/hover-feels.test.mjs`.

## Decisions taken (round 2)

13. **Where options**: the zone's areas, and the named things (objects, doors, buildings, sets) within
    `NEAR_PARTY` (12) squares of the speaking hero, as the BOARD lists them, each name once (case-blind), only on
    squares the party has seen (`stage.walk` refuses any other, so offering it would only spend tokens); then every
    figure the party sees but the speaker. 47 to 53 options on Thimblewick with everything known; 25 to 35 in a
    real game. With 12 squares the old well is not offered from inside the Inkwell Tower: the DM answers that.
14. **Two names of one square add up** (measured: "I head over to the statue" gave "The statue of Thimble the
    First" 0.63 and "thimble statue" 0.28): the place's probability is the sum over its names, then PLACE_SURE.
15. **The walk is tried on a fork** (`sorting.walk`): a refused walk changes nothing and the DM answers the words.
    Then `after_move` exactly as a click (notice, a meeting, settle); a pass ends the turn and runs `after_turn`.
16. **The floor says "The DM is thinking" during the sort** (about 0.2 to 0.6 s): `commands.say` closes it with
    reason `dm` before the job knows. Not changed (the command never calls the decider; that would hold the lock).
17. **Feelings: who is named** = a word of a figure's name, capitalised, three letters or more, not an item id or
    a kind id ("pie" never names the Grand Pie), as a whole word of the player's text, for a figure the party sees.
    Who spoke = a line event of the answer by a non-hero figure (Folio counts). One ask for all of them. A failed
    DM answer asks nothing. The first view is a view: null -> 2 is a beat too.
18. **Feelings in the prompt**: a FEELINGS part of the turn prompt (only when someone in sight has a view), not
    the system prompt (it stays fixed for the provider's cache) and not the BOARD rows (`board_text.py` is not this
    package's). Words: "Maple Crumbsworth feels: likes the party".
19. **The hover line** `.feels` under the hint, on every screen (a watching one too), like `marks`; "hates you",
    "dislikes you", "neutral towards you", "likes you", "loves you".
20. **Persuasion only for the hero who spoke**: Roman's words are not Nina's argument when the DM asks for Nina's
    check. The state starts with a frame ("as a fair game master would: a clear reason that speaks to what the
    listener cares about is strong; a bare demand is weak"): measured, without it the best argument scored 1.45,
    with it 1.86, and "let us in" 0.03. Each roll in an answer asks once; a repair round that rolls again asks again.

## Seen on two screens (2026-11-18, game g-20261118-112216, port 8824, one Chrome on the test machine, two windows)

- "I walk to the old well" (Roman by the tower door): sorted walk 0.99, the old well, in 215 ms (649 tokens); the
  hero walked at once with only his own line; the thieves noticed him on the way and the fight began as after a
  click. `recordings/round2-sorting/02-walk-well-*.png`, `03-at-well-*.png`.
- "I walk to the well and look down into it" (Nina, in the fight): sorted for the DM; the DM answered (13 s).
  `04-look-down-*.png`, `05-dm-answers-look-guest.png`.
- "please could you take me to the mayor": walk to the Mayor (a figure goal), no DM line. `06-to-the-mayor-*.png`.
- Roman to Maple, "Good morning, Maple! Your bread smells wonderful...": Maple null -> 3, the hover reads
  "likes you" on both screens (`07-maple-before-*.png`, `08-maple-likes-you-*.png`); Nina's kind request after it
  kept her at 3 (the model did not score 3.5), the Mayor went to 3 (`10-maple-after-nina-*.png`).
- Persuasion: Nina's offer to Nib in the fight ("Official Pie Inspector... first slice of every pie") was rolled
  with advantage, "7 17 + 5 = 22 vs DC 10 SUCCESS a convincing argument", on both screens (seq 75, read from each
  screen's `dm.moments()`). No screenshot of that card: three later tries got either no check from GLM or a check
  the model scored under 1.5 (seq 170, one die, no note).

## Cost, measured (the run above, plus scratch probes of the questions)

| what | calls | tokens in | neurons |
|---|---|---|---|
| sorting (2 questions), one per message | 9 | 572 to 988 | 12.5 to 21.6 a call |
| feelings (2 or 3 people), after each DM answer with someone in it | 7 | 586 to 926 | 12.8 to 20.2 |
| persuasion (1 question); twice in one answer when the repair round rolled the check again | 3 | 328 to 338 | 7.2 to 7.4 |
| the whole live run (19 clef + 6 clef-flash life calls) | 25 | 15,113 | 283.7 |
| scratch probes before the run (10 sorting, 3 feelings, 10 persuasion) | 23 | | about 243 |

So a player's message costs about 15 to 40 neurons with the feelings ask (the sorting ask is most of it). At 9,000
a day that is some 250 to 500 messages, besides life.
