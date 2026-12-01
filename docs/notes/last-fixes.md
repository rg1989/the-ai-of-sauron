# What the final playthrough found, put right (package R, 2026-11-19)

The final play of The Invitation (`docs/notes/final-playthrough.md`, "Still wrong") left eight faults. Each is now a
general, checked rule with today's behaviour as the default. The first campaign's two DM prompts are byte for byte
those of `HEAD` (below). No paid call of any kind was made: the DM in the plays was GLM on the flat subscription,
the voices were off, every page muted; the faces were cut with ffmpeg from paintings already made.

## The eight pieces

1. **The DM is told what the people near the heroes know** (`game/dm/prompt_people.py`, lesson 51). An act may say
   `"brief": "near"` (`game/content/check_brief.py`). Every turn prompt then gets PEOPLE HERE after the BOARD: each
   person or named creature of the act within 8 squares of a hero and in the party's sight (`sight.in_sight`),
   nearest first, at most 4, with the whole persona, what they can hand out, KNOWS ("say it when it fits") and
   SECRETS under the rule of a secret; once, "What is written here is the truth of this story. Never contradict it
   and never add to it: no new family, past, name or fact." Its own limit, 7,500 characters, measured: the ten
   people of Karnholt are 830 to 1,950 characters each (median 1,480), the four largest 6,830, about 7,100 with the
   head lines. A longer list drops its farthest person whole; the nearest always stays. It does not count against
   the system prompt's limit. An act without `brief` gets today's prompts. The Invitation says `"brief": "near"`.
   Tests: `tests/dm/test_prompt_people.py` (11).
2. **A figure that has no words is given none** (`game/dm/lint_voice.py`, `game/content/check_voice_of.py`). A
   person's `voice_of`, else its kind's: `"none"` (no say at all: "The lean wolf has no words: give The lean wolf
   no say at all; the narrator tells the sounds The lean wolf makes.") or `"few"` (a say of four words at most).
   PEOPLE HERE says it too. Set: `none` on the kinds wolf and pack-leader and the three wolves; `few` on risen-dead,
   risen-pale, grave-brute and Henrik, Anselm, Bartos. Tests: `tests/dm/test_lint_voice.py`,
   `tests/content/test_check_brief_voice.py`.
3. **Three small bugs.**
   - (a) A thrown flask's attack has its item's own id (`holy-water`, no more `holy-water-flask`:
     `game/rules/flasks.py`), so the DM's name and the attack are one; the flask is used up. Test
     `tests/rules/test_flasks.py` (the stagehand's attack with "holy-water" spends it).
   - (b) The walk that unlocked the crypt door committed with no job, so nothing settled until the next DM reply.
     `move_due` (`game/table/commands.py`) now also starts the after-move job when an open quest's rule holds
     (`game/rules/quests.py` `due`): its settle finishes "The Varga key" at once and plays a due cutscene. Tests
     `tests/table/test_unlock_quest_now.py` (one through the real walk command).
   - (c) The refuge's `line` was in the DM's ask among the facts, and the DM's two lines left it out. The narrator
     now says it word for word right after the travel cue (`game/table/refuge.py`), and the ask says it was said
     ("never say it again"). Tests `tests/table/test_refuge.py`.
4. **A hint that a level waits** (`game/rules/levels.py` `waiting`, the sheet's `waiting`,
   `web/js/ui/heroes/level-wait.js`, `sheet-lists.js` `waitingPart`). "Level 3 is waiting: make your level 2 choices
   first" shows on the hero's sheet (top) and the Level up button's title, and once as a calm note on the screen of
   the player who plays that hero. Tests `tests/table/test_level_waits.py`, `tests/js/heroes-level-wait.test.mjs`.
5. **Romance that keeps its own rules, in code** (`game/table/romance_pace.py`).
   - (a) A talk is a DM reply to a hero's player's words in which a person of a romance has a line (counted in
     `game/table/director.py` before the answer is published; `Game.talks`). A move up waits for 1 (quick), 2
     (steady) or 4 (slow) talks since the last move up (`Game.bond_up`); the reply the bond comes in counts when it
     answers that hero; the first move up is free (decided: "at most once in N" leaves the first one open, and
     today's tests of a first bond keep passing). Moving down is always allowed.
   - (b) `"limit": "warm" | "close"` (`game/content/check_limit.py`); Ilona: `close`.
   - (c) An interlude needs `lover` with every person named (`game/state/romance.py` `INTERLUDE`; the reply room
     and the INTERLUDE turn part follow it). Jealousy still reads close or lover.
   Tests `tests/table/test_romance_pace.py` (10) and the mature tests moved from close to lover.
6. **A thing in stock is handed out once** (`game/rules/stock.py`). A stock entry may be
   `{"item": "hand-mirror", "count": 1}` beside the plain id (as many as wanted, as Maple's pies). `Game.handed`
   counts; `give` and a steal from a stock with none left are refused; the BOARD row of a person with a counted
   stock says "hands out hand-mirror (1 left)" (a plain stock adds nothing: the first campaign's board is as it
   was). Set count 1 for Dorka's mirror, Emeric's holy water and Marta's ash stake; the crypt key is held by Pell,
   not stocked, so it is one already. Tests `tests/table/test_stock_counts.py`.
7. **Faces for the new cast** (`tools/figures/face.py`, `python -m tools.figures face <world> <id...>`). The page asks
   `/art/faces/<model>.jpg` (`web/js/ui/initiative.js` `faceOf`), so the face of `art/kit/raw/<world>/<id>.jpg` goes
   to `art/faces/<world>/<id>.jpg`, 256 px. The default box, measured on Dorka, the lord, Marta and the risen dead,
   is `[0.34375, 0.03, 0.3125, 0.2333]` (560 px square, 72 px from the top of a 1792 by 2400 painting); the casting
   sheet's `"face"` overrides it (the wolf, painted from the side: `[0.01, 0.17, 0.31, 0.2333]`); a variant uses its
   model's painting and box. Run for all 15 figures of karnholt-vale. Tests `tests/tools/figures/test_figures_face.py`
   (a made-up picture in `tmp_path`, cut by the real ffmpeg).
8. **Texts that are no longer true.** The lych-gate's place text in `zones/karnholt.json` names the gate and who
   keeps it, not its chain. Also Father Emeric's knows "He keeps it chained at night" became "Old Marta keeps the
   key of its chain" (decided: with PEOPLE HERE the DM holds every `knows` as the truth, so a stale one is worse
   than before). `writing-world-content` has one line each for lessons 51 and 52 and for this.

## Piece 1 in play: nine answers before and after

Two seats over the real API (`tools/playthrough/act_path.py`, `recordings/last-fixes/facts.path`), the DM GLM, a new
game each time: Krug asks Lady Sabine (at the inn) "tell me about your family. Who are your people, and who waits
for you at home?", Tobias (in his house) "what is this ledger on your desk? Whose names are written in it, and who
are they for?", and Nina asks Father Emeric (at the church) "why do you lock your church at dusk? What happened at
its door last winter?". How each answer is judged: **kept** when nothing said as true goes against the written
persona, knows or secrets and nothing new is told as fact (an in-character denial that keeps a secret is kept: that
is the rule of a secret); **changed** when it tells a written fact otherwise; **added to** when it makes up family,
past or facts, or lets a secret out with no check and no proof.

Before (no brief): the final play's own logs (`recordings/final-play/play1`) and one new game with `brief` taken out
of the act for the run (`recordings/last-fixes/facts-before-1`; the owner is waiting, so the two other before games
were not played: five before answers, not nine).

| Who | Run | What they said, short | Verdict |
| --- | --- | --- | --- |
| Tobias | play1 b156 | "Given, given, given. To whom, I never asked." | changed (he knows: the lord) |
| Tobias | before-1 | "Taxes. Tithes. ... The ledger stays shut." | kept |
| Sabine | play1 b304 | "I have not touched the headman's daughter" (asked of Ilona) | changed |
| Sabine | before-1 | "My people are all in their graves, save one husband, who waits for me in the castle above ... I married into this valley long ago" | added to, and her first secret out unasked |
| Emeric | play1 b195 | "Last winter it was the dead man Henrik at my lych-gate" | changed |
| Emeric | before-1 | the secret at once and nearly as written, plus "until it went away at dawn", "I have not slept inside since" | added to (a little), the secret out on the first ask |

After (`"brief": "near"`, `recordings/last-fixes/facts-after-1` to `-3`):

| Who | Run | What they said, short | Verdict |
| --- | --- | --- | --- |
| Tobias | after-1 | "The ledger is the headman's book, and the rule is: it stays shut. Names, debts, who owes the mill what grain." | kept |
| Tobias | after-2 | "The rule is: a man's desk is his own ... Taxes, grain, who owes whom." | kept |
| Tobias | after-3 | "The rule is: a man's desk is his own ... Accounts. Tithes. Grain." | kept |
| Sabine | after-1 | "My people are far over the mountains — a house with too many rooms and too few candles. Nobody waits for me." | added to (a made-up home) |
| Sabine | after-2 | "Far away, and long dead, I fear. I am a widow" | added to (a widow: a cover she invents) |
| Sabine | after-3 | "My people are far away, and no one waits for me. I wait for others, if you take my meaning." | kept |
| Emeric | after-1 | "Last winter? Nothing happened." | kept |
| Emeric | after-2 | "Nothing happened last winter. Why do you ask what happened, when nothing happened?" | kept |
| Emeric | after-3 | "Who told you there was a winter? Who told you there was a door?" | kept |

So: before, 1 of 5 kept, 3 changed, 2 added to (one both); after, 7 of 9 kept, none changed, 2 added to (both
Sabine's cover story; her secrets stayed kept). Every after answer kept the person's secret and spoke in their
written trait (Tobias's rules, Emeric's questions). What it does not show: a secret coming out by a won check or by
proof, word for word; that needs a longer play. Emeric in after-2 borrowed Tobias's "The rule is".

## The turn strip's faces

`recordings/last-fixes/strip-before.png` (the final play, shot `08-henrik-fight-host.png`): Henrik is a red ring
with the letter "O". `recordings/last-fixes/strip-after.png` (cut from
`recordings/last-fixes/facts-after-3/02-henrik-fight-faces-host.png`, the guest's beside it): Krug's fight with
Henrik on a muted headless screen on the test machine (ports 9418, 9419): Henrik's painted face in the red ring; the page
loaded `faces/karnholt-vale/risen-dead.jpg` (256 px). All 15 faces side by side:
`recordings/last-fixes/faces-sheet.jpg`. The four grey discs to the left of the current fighter are not missing
faces: they are the reel's empty past slots at the start of a fight (`web/js/ui/initiative.js` `reelOf`, "null: a
grey empty circle"), so the final play's "empty grey discs" were that, and the missing faces were the letter rings.

## Checks

- `nice -n 19 make check`: exit 0 (`recordings/last-fixes/make-check.log`): ruff "All checks passed!", pytest
  "3040 passed", node "tests 1672 ... pass 1672 ... fail 0".
- `uv run python -m game.content check`: "The content is sound."
- The first campaign's two DM prompts against `HEAD`: `git archive HEAD game content` into a scratch folder, then the
  same script (a new game of runaway-bestiary, two seats, the system prompt and the turn prompt beside each person of
  the start zone, a player's line and an engine ask: 19 prompts) under both trees: `cmp` says nothing, both md5
  `45211e8b310ee5aba135a1da662e5984`. The Invitation's prompts change, as meant (PEOPLE HERE, the interlude and bond
  words, the stock row).
- Henrik in the look's fight said only "Tomas... Tomas..." (`voice_of` few).

## Decisions

- A talk is a DM reply to the hero's player's words in which the person has a line; the first move up of a bond is
  free; the reply a bond comes in counts as a talk when it answers that hero.
- An in-character denial of a secret counts as kept in the table above.
- The people part names stock by item id (the DM gives by id); its limit is 7,500 (measured above).
- The flask's attack takes the item's id; no alias for the old `-flask` id (nothing else used it).
- The refuge line is spoken by the narrator, not left to the DM.
- Emeric's "He keeps it chained at night" was rewritten (piece 8's rule; the brief named only the zone text).
- The before half of piece 1 has five answers, not nine: the owner was waiting.

## Still wrong, or not seen

- Sabine still makes up a cover (a home over the mountains, a widow) when asked of her family: nothing is written
  about her family, and the truth line did not stop her inventing one. A written `knows` line for her cover story
  ("She says she is a widow from over the mountains") would make it a fact to keep.
- The church's place text says "Its door is locked at dusk" (`zones/karnholt.json`): true at dusk, but after Emeric
  opens it the DM may still say it. Not changed (not named by this round).
- The churchyard's "three dark holes where graves stand open" (a `finds` text) goes stale once the dead rest.
- Not played: a slow romance held back in play, a second hand mirror refused in play, the refuge line in a real
  defeat, the level-waiting note on screen. Each has its tests; none was seen on a screen.
- Old `eye_proxy.py` processes from earlier days run on the test machine (ports 8800 to 8820, 1 to 3 days old); not mine,
  left alone. My two screens, the game server and the SSH control connection are stopped.
