# The Invitation, played whole (package Q3, 2026-11-19)

**Yes: two people can play The Invitation from the menu to its end tonight.** No moment stopped the story. The worst
faults are the DM's words: it never sees a person's `knows` or `secrets` (engine), so it makes up facts, and it gave
the dumb dead full sentences (fixed in the content). Level 3 also waits until each player makes the level-2 choices.

No paid call of any kind was made. The DM was GLM (flat subscription), `VOICE=off`, both pages muted
(`?mute=1&speed=6`), the two headless screens on the test machine (ports 9415, 9416), the game on port 8800, all under
`recordings/final-play/`. Screens and servers were stopped at the end.

**Before and after the other agent's work.** The lead said the other agent had finished after `bargain5`. These ran
before that note: `play1`, `replay-lord`, `bargain1` to `bargain5`. Their servers were started from a tree where
part of that work was already in place: the `fade` cue and the dropped lines after a catch show in their beats.
These ran after it, on new servers: `trick1`, `beaten`, `romance`, `romance2`, `solo`.

## 1. The whole act, two seats, one game (`recordings/final-play/play1/`)

The host (Roman's page, Krug Fernhollow, half-orc ranger) and the guest (Nina's page, Nina, elf bard), Story
difficulty, Veiled. On the host's screen: Multiplayer, the story list (The Invitation with its cover and the line
"A story for adults ..."), Play this story, Take Krug. On the guest's screen: Take Nina. The host ticked the
agreement. Begin stayed shut with "Waiting for Nina to agree to a mature story". The guest ticked, then Begin.

**Clock:** Begin 08:24:50, the end of "The invitation" 09:12:47: **48 minutes**. Of that, the game took 12 minutes
(716 s of waiting for the DM and the floor). The other 36 minutes were mine: reading the replies, three fixes to my
own tool, screenshots. **Player turns: 69 commands**: 21 lines typed, 8 attacks, 8 End turns, 32 moves (23 multi-step
walks, 8 walks, 1 travel). The DM answered 43 times: median 11.8 s, the slowest 31 s, none failed. The replies hold
183 lines, 4,465 words and **25.5 minutes of voiced speech** at speed 1 (the prologue and the first cutscene are not
counted).

**For people:** a script plays faster than people. Two people who listen to every line (about 27 minutes), wait
for the DM (about 10 minutes), and type 21 lines and fight four fights (about 25 minutes) need **about 60 to 75
minutes for the shortest whole path**. A party that talks to everyone and courts someone needs more, perhaps 1.5 to
2 hours.

Stages reached, in order (beat numbers from `beats.jsonl`; the first 19 beats were before my stream opened):

1. Opening and "The pass closes": Luca warns the party and walks back to the well (beats 20 to 25).
2. The inn: Dorka lends Nina the hand mirror (`give`, 112); Abram names the three tools (124 to 129); Sabine fences
   with Krug (133 to 137).
3. The headman's house: Krug reads the ledger and "The bargain" opens (154); Ilona answers him (166 to 171).
4. Luca in the square (180 to 183). Father Emeric unlocks the church (`unlock`, 204), gives the holy water (207);
   "The locked church" is done (210).
5. Marta gives the ash stake (218). "The hunter's tools" is done (224).
6. Henrik: Krug's blow opens the fight (227 to 231). Nina names him and promises Tomas's marker: `rested` (247),
   `fight_over`, "Who rose?" is done, the churchyard opens, **both heroes reach level 2** (253 to 260).
7. "The lord at the door" (268 to 277), when Nina walks back in near Abram. The lord **walked through the inn** to
   reach the yard door (see section 5, fix 1).
8. The mirror on Sabine: "The guest at the inn" opens, then is done (294, 309); `flee` through AV18 and
   `story_move` to the churchyard (313, 314).
9. Pell gives Nina the crypt key after a deception check, 21 against DC 13 (328 to 330). Luca joins (`join_party`,
   343).
10. The churchyard (`travel` of Krug, Nina and Luca, 348). Anselm is laid to rest by words (364). Bartos: Krug's
    arrow knocks the greataxe from his hands (380). Sacred Flame, Luca's longsword, then Nina's promise: `rested`
    (438), "Two more graves" is done (448). The wolves: the leader is slain by Krug (498), the grey wolf by
    **Luca, fighting beside the party by code** (535), and the lean wolf is stared down (`rested`, 550).
11. The crypt door opens with the key (`unlock`, 563). "The Varga key" is done at the next reply (572).
    "The crypt opens" plays (578 to 585).
12. Nina throws the holy water: Sabine is driven off (`rested`, how trick, 600). "The Varga crypt" and "The
    Invitation" are done (602, 611). "The invitation" plays (613 to 620).
13. **Level 3** came only after both players made their level-2 choices (`level_picks`, `level_up` 623 to 626,
    09:14).

Quest end states: The Invitation done; The pale daughter **open**; Who rose? done; The locked church done; The
hunter's tools done; Two more graves done; The Varga key done; The Varga crypt done; The guest at the inn done; The
bargain **open** (opened at the ledger, never finished); The bell-ringer's master never opened. Levels: 1, then 2 at
Henrik, then 3 after the picks.

Music, read from `dm.music()` on both muted pages (`soundOn: false` and `never: true` throughout; no sound was
played):

| Moment                 | Track                                                                                             |
| ---------------------- | ------------------------------------------------------------------------------------------------- |
| The village            | `village/grim`                                                                                    |
| Inside the inn         | `tavern/calm` ("inside The Last Lantern", from the page's own fade log after a reload in the inn) |
| Danger, near Henrik    | `village/dread`                                                                                   |
| The fight              | `village/combat`; `churchyard/combat` for the wolves                                              |
| The crypt's boss fight | `crypt/bride`; `crypt/dread` before the fight (run `beaten`)                                      |

Both pages showed the same track at every moment.

## 2. The acceptance list (`docs/acceptance.md`, read for this act)

1. **No invented people:** held. The lint refused unknown names ("Loosened", "No wolf is here on the BOARD") and the
   repair mended them. The narration did describe figures the party had not seen yet: Anselm "by the black yew" on
   arrival (beat 350), the wolves "risen" (367).
2. **What a figure carries:** broken, mildly. Lines that passed: Sabine "turns her wine glass" while she holds
   nothing (135); Bartos "the axe is heavy tonight" after he had dropped it (394). The repair caught many others: a
   rope, a key, a ledger, brushes, a cloak.
3. **What happens is shown:** mostly held. Every give, unlock, flee, `story_move`, `join_party`, travel, rested,
   slain, fade, down, rise and level_up came as a cue. Broken:
   - The holy-water throw rolled the dagger, and the flask stayed in Nina's pack (591 to 598).
   - Nina "runs down the lane", but she did not move (242).
   - The DM's own walk took Nina out of the crypt while she said she went in (568).
   - The lord stood inside the inn (fixed).
4. **Turns:** held. One current fighter each step and End turn worked. The creature turns ran, and Luca's turns ran
   by code. A downed fighter "misses the turn". No snapshot outside a fight had a fight. `checks.py` was not run on
   the two streams, but both screens showed the same step on every shot I opened.
5. **The party travels together:** held. Krug, Nina and Luca travelled into the churchyard (348) and to the porch
   after the defeat (784).
6. **A covered hero stays readable:** not seen (I did not turn the camera).
7. **Who speaks is plain:** held for people. Every speaker stood on the board, and the repair moved away
   "Old Marta is not here" and "Bartos is not here". Broken for creatures: Henrik, Anselm and Bartos spoke whole
   sentences, and the wolves "spoke" narration (234, 245, 362, 409, 412, 471, 523). This is fixed in the content
   (section 5, fix 2).

The slice, end to end:

- The title, the story card with its cover, the lobby, Invite friends (`http://guest.localhost:8800`), and nothing
  before Begin: all held.
- A mature act waits for every player's agreement: held.
- In the solo game the guest's page has no Take buttons and says "This is Roman's solo game. You can watch.": held.
- The difficulty shows Story in the lobby. Changed to Hard in play, the next roll card showed Sabine's AC 15
  (Story: AC 8): held.
- A server restart with a game in play goes on with Continue (every replay): held. A reloaded host page opens on the
  title, and that pauses the table until Continue is pressed. My tool now presses it.
- Prologue, opening and cutscene: held.
- "Break it": only a refused kiss and a bargain were tried.

`make check` was not run (the brief forbade it while the other agent worked). `uv run python -m game.content check`
says "The content is sound." and `nice -n 19 uv run pytest -q tests/content tests/dm` gives 1154 passed.
`uv run ruff check tools` and `uv run ruff format --check tools` are both clean.

## 3. The other plays

**The bargain** (from `play1/save-after-crypt-opens.json`, outside a fight). Before my text fix:

- `bargain1`: the first answer failed in GLM (the first try timed out at 18 s, then the second gave broken JSON:
  "The DM lost the thread"). The same line again was clean: Sabine spoke, confessed the marks, then `fade`. "The pale
  daughter", "The Varga crypt" and "The Invitation" were done, and the ending played.
- `bargain2`: `fade` came after her first line. Three of her lines and her walk were dropped ("an earlier step of
  this reply ended them"). The quest was done and the ending played. The narration then spoke of "the confession"
  nobody heard, and of her straightening her coat after she had gone.
- `bargain3`: `fade` came first, and every line of hers was dropped. Luca said "she gave us the hour he sleeps",
  which was never said.

The quest was finished in 3 of 3 tries; it no longer stops, as the last builder saw. Her words were lost in 2 of 3.
After the fix (section 5, fix 4), in `bargain4` and `bargain5` she spoke first, then `fade` and the quest finished,
with no line dropped (2 of 2).

**The trick** (`trick1`, mirror): one line. Sabine: "Take it away ...", `fade` how trick, both quests done, the
ending played. Play 1 ended by the holy water (a trick) too.

**A romance** (`romance`, `romance2`, from `play1/save-before-churchyard.json` with Krug, Ilona, Tobias and Luca
in the headman's house):

- Before the fix (`romance`): Krug's two lines moved Ilona's bond from warm to close, then to lover. Her second
  reply asked him to stay the night (beats 354, 368, 370). Her `refuses` was broken, and so was the pace "slow". Luca
  left stiffly, in narration only.
- After the fix (`romance2`): the same two lines brought her bond to close and no further. She said a hand was all
  she would give. The DM opened an interlude (card `interlude-ilona`, beats 370 to 375). It was a night side by side
  at the hearth, her hand in his: 5 lines, about 150 words, nothing past a held hand.
- "I lean in and try to kiss her": refused in words (382). The bond stayed close.
- Luca, asked: hurt and jealous in words, 2 lines. His `feels` changed. No bond moved.
- Nina and Dorka at Veiled: Nina helped without being asked (warm to close; Dorka also gave her a **second** hand
  mirror, 405). She then asked to go up to Dorka's room: bond lover, interlude card `interlude-inn-room`, 5 lines,
  147 words. It was not refused, and it cut away after one line ("Later, ...").
- Not seen: an interlude refused for a passing "no" or "not". No player line held one.

**A beaten party** (`beaten`, Hard, from the crypt save). Nina's Sacred Flame opened the boss fight (music
`crypt/bride`). Both heroes then passed. Sabine downed Luca, then Nina, then Krug (rounds 1 to 10, about 15 minutes):

- `rise` for all three, `fight_over`, and a travel to Karnholt.
- The DM: "Grey dawn on the church porch ... Emeric has dragged you here in the night". Emeric then spoke.
- Shot `beaten/02-church-porch-dawn-host.png`: all three stood at 1 HP, Nina on the church door square (AH10).
- Not told: the act's "one more night has gone the lord's way". No quest moved.

**Solo** (`solo`, short): New Adventure, The Invitation, Take Vex. The guest's page had no Take, and its agreement
box was absent (a watcher). The host ticked, then Begin; the opening and "The pass closes" played. One talk with
Luca, the walk to the lych-gate, Vex's blow (11 damage). Henrik moaned only "Tomas... Tomas..." (the fix held).
Round 2 was Henrik's miss and a natural 1, then Marta's hint. Then I stopped. From Begin to that point took 4
minutes.

## 4. What I fixed in the act (`content/worlds/karnholt-vale/acts/the-invitation.json`)

1. **"The lord at the door" staged him inside the inn.**
   - Before: stage cell M15 (the yard door). From his gate, the shortest path went in at the front door and across
     the room (in every earlier play too: `recordings/churchyard/play1`, `crypt-fixes`). With a hero on M15 he
     stopped at N14, inside. He stayed there after the scene, while Sabine said "the lord has gone back up his
     road" (`play1` beat 269, shot `09-lord-inside-the-inn-guest.png`).
   - After: stage R12 (outside the front door), `after` a walk back to X3. The first line says "the door of The
     Last Lantern", and the beat says "in the snow just outside the inn's front door".
   - Replay (`replay-lord`): his path stopped at R12, he walked back to X3, and the room answered him. Fixed.
2. **The dumb dead and the wolves spoke.**
   - Before: each trait began with something else. The prompt keeps about 60 characters of a trait, so "he cannot
     speak" was cut off.
   - After: Henrik, Anselm and Bartos lead with "he cannot speak, ..."; the three wolves lead with "a beast with no
     words". There is also a house rule: "The risen dead and the wolves have no words: never give them a line ...
     Only Henrik keeps one word, his son's name, Tomas."
   - Replay (`solo`): Henrik said only "Tomas... Tomas..." and the narrator told his moan. Anselm, Bartos and the
     wolves were not replayed.
3. **Facts the DM must keep, where it can see them.** A new house rule, "The truth you keep until the heroes find
   it":

   - Sabine drinks from Ilona (two marks under her collar), and "The pale daughter" is done when the heroes learn it.
   - The ledger is the lord's bargain, and Tobias struck out Ilona's name.
   - Last winter the lord stood at the church door.

   Before, the DM had Sabine deny it and Abram blame "something under the churchyard". Emeric invented Henrik
   standing at the church last winter. "The pale daughter" never finished. Replays: in `bargain1`, `bargain4` and
   `bargain5` Sabine owned the marks, and "The pale daughter" was done in four of the five bargain tries (all but
   `bargain3`). In `romance2` Ilona showed the two marks herself. Tobias and Emeric were not replayed.

4. **Sabine's bargain said "leave her standing" outside a fight.** The DM caught her anyway, and the engine then
   drops her later lines.
   - After: "Taken, in a fight or out of one, she first says what she knows in her own words; only then, after her
     last line, catch her with how befriend ... then finish 'The Varga crypt' with quest". The "crypt opens" beat
     says the same.
   - Replay: before, 2 of 3 tries lost her words. After, 2 of 2 were clean.
5. **Ilona's `refuses` did not hold.**
   - After: "while the bite still weakens her, anything past words and a held hand: no kiss, no night together, and
     her bond stops at close; also pity and being rescued against her will (she is betrothed to Luca and does not
     love him)".
   - Replay (`romance2`): the bond stopped at close, and the kiss was refused.

I did not touch the other agent's lines in this file (Sabine's `gone.cue`, the `guards`). After every edit the
content check said "The content is sound."

## 5. Still wrong, sorted

### Stops the story

Nothing. The nearest: one GLM answer in 85 failed whole ("The DM lost the thread", `bargain1/server.log` 09:20:11:
the first try was cut at 18 s, then the second gave broken JSON). Saying it again worked.

### Wrong but playable

1. **The DM never sees `knows` or `secrets`** (engine).
   - `game/dm/prompt.py` `_cast_line` sends only the persona, cut to its role and the first clause of its trait.
     This act's system prompt is 12,807 characters against `PROMPT_LIMIT` 9,000, so it sits at the last shortening
     level.
   - No code reads `Person.knows` or `Person.secrets` except the content checks (`check_words.py`,
     `check_adults.py`).
   - Effects in `play1`: Emeric's invented story (beat 195); Sabine's denial (304); Tobias "To whom, I never asked"
     (156); the pale daughter never finished.
   - Suggested fix: send the knows (and the secrets, as DM-only) of the people in sight in the turn prompt. Or
     write a check that warns when an act's facts live only there. Lesson 51.
2. **A creature that cannot talk can still be given lines** (engine). `talks: false` is read only by
   `game/table/jobs.py` (who speaks first when noticed). No lint refuses a `say` by such a figure. The content now
   leads with "cannot speak", and the solo replay held. A lint rule in `game/dm/lint*.py` would make it sure.
3. **The holy-water throw rolled the dagger.**
   - The DM asked for the attack `holy-water` (the item's id); the repair says "Nina has no attack called
     holy-water" (`play1/server.log` 09:12:07). The attack is `holy-water-flask`.
   - The roll was the dagger's, the narration "shatters against her breast", and the flask stayed in the pack
     (beats 591 to 598).
   - Fix: let the repair or the attack step accept an item's id for its attack.
4. **A door the key opens finishes "The Varga key" only at the next DM reply**, not on the walk that unlocks it.
   "The crypt opens" (`quest varga-key` + `meet sabine`) therefore cannot fire on that walk: someone must speak first
   (`play1` beats 563 to 578). `game/table/stage_quests.py`, or the walk command, does not settle quests after an
   unlock.
5. **The DM walked Nina out of the crypt** when she said "I go down into the cold of the crypt" (beat 568: path
   [40,12] to [39,15]). The crypt is the mausoleum's inside, not below it. The zone's place text "The Varga crypt"
   could say "the inside of the mausoleum, on the same level" (`zones/churchyard.json`, not my file).
6. **Level 3 waits for the level-2 picks.**
   - A player who pressed "Later" on the level-2 card gets no level 3 at the act's end, and nothing says why. It
     came at once when the picks were sent (beats 623 to 626).
   - `game/table/stage_level.py` `level_ups` and `answer`: the next level comes only after the pending picks.
   - Suggested fix: a note on the level-3 milestone ("choose your level-2 picks to reach level 3"), or level up and
     keep both picks pending.
7. **A romance's pace is only words.** Ilona ("slow") went warm, then close, then lover in two replies before the
   content fix. Nothing in `game/table/stage_romance.py` holds a slow person back. **An interlude opens for anyone
   close**, even when their `refuses` forbids more (`romance2` beat 370, `game/dm/acts/interlude.py`).
8. **A beaten party loses nothing.** All three woke at 1 HP on the porch. No open quest went "the lord's way" (the
   design, section 6.3). The act's refuge line ("one more night has gone the lord's way") was not told. Nina stood on
   the church door square (`beaten` beats 780 to 790; `game/table/refuge.py`).
9. **Dorka gave a second hand mirror** to Nina, who already held one (`romance2` beat 405). A person's `stock`
   gives without limit.
10. **The DM contradicted the board:**
    - Luca twice said Pell still had the key after Nina held it (`play1` 442, 447).
    - Pell and Marta spoke of the chained lych-gate after Marta had unchained it (332, 345). The lych-gate's place
      text in `zones/karnholt.json` says "chained at night until Old Marta unchains it". After Henrik rests it
      should read as open (zone file, not mine).
11. **Narration of unseen figures**: Anselm "by the black yew" and the wolves before they were in sight (350, 367).
    `lint_here` checks speakers, not narration.

### Looks odd

- The turn strip showed three empty grey discs before the current fighter (`play1/08-henrik-fight-host.png`).
- Counting slips in narration: "two souls to go" after Anselm (one left); "three open graves yawning" after all
  were filled; "all six laid back" (three).
- Abram said Dorka was "back from the yard" while she stood at the bar (98).
- Sabine moved a wine glass she does not hold (135).

The three faults that were the other agent's task:

- An interlude refused for a passing "no": not met.
- The bargain's reply cut after Sabine is gone: no longer cut, but her words were dropped until fix 4.
- The pale light at a bargain: the beats now carry the `fade` cue. Not looked at on screen.

## 6. Tools made

- `tools/playthrough/act_drive.py`: one step at a time through any act, as two players over HTTP and SSE (bot.py),
  with two muted screens.
  - Commands: new, agree, begin, heat, difficulty, rest, say, walk, go, attack, travel, end, steal, pickup, picks,
    snap, wait, eye start/go/stop, shot, js, music.
  - `go` walks through seen squares only.
  - A screen that closed itself is started again, with Continue pressed.
  - It logs `steps.jsonl` (the clock and the turn count), `beats.jsonl` and `last-state.json`.
- `tools/playthrough/act_path.py` and `tools/playthrough/the-invitation.path`: play 1's path as a file of
  act_drive lines, with `expect <quest> <state>` checks. It stops at the first refusal or failed expect, so a person
  can take over. The wolves' fight is left to play by hand. **Not run as a whole**: written from play 1's steps
  after the play.

## 7. Shots, saves, logs

Shots, both screens each, under `recordings/final-play/`:

- `play1/02-stories-host.png`
- `play1/03-lobby-guest-not-agreed-host.png`
- `play1/05-opening-host.png`
- `play1/06-inn-host.png`
- `play1/07-marta-henrik-danger-host.png`
- `play1/08-henrik-fight-host.png`
- `play1/09-lord-inside-the-inn-guest.png`
- `play1/10-churchyard-arrival-host.png`
- `play1/11-crypt-opens-host.png`
- `play1/12-the-end-host.png`
- `beaten/01-boss-fight-host.png`
- `beaten/02-church-porch-dawn-host.png`
- `solo/01-solo-lobby-guest.png`
- `solo/02-solo-henrik-host.png`

Saves:

- `play1/save-before-churchyard.json`
- `play1/save-before-crypt-door.json`
- `play1/save-after-crypt-opens.json`
- `play1/save-the-end.json`
- `romance-start.json`

Each run's folder holds `beats.jsonl`, `steps.jsonl`, `server.log` and `saves/`.
