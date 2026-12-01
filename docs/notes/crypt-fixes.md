# What the engine could not do in the crypt (package Q1, 2026-11-19)

The churchyard's builder (`docs/notes/churchyard.md`, "What the engine could not do" and "Still wrong") wrote down
eight faults of the engine. Each is now a general, checked rule with today's behaviour as the default; the first
campaign's two DM prompts are byte for byte those of `HEAD`. No paid call of any kind was made: the DM in the play
was GLM on the flat subscription, the voices were off.

## The eight pieces

1. **A peaceful line is no blow** (`game/dm/declares.py`). An attack word after a negation or a refusal in its own
   clause ("I will not strike", "rather than attack", "do not strike") counts for nothing; idioms ("strike a
   bargain", "hit the road") are talk; a weapon is a thing in a hand: its name declares a blow only when it is aimed
   with a preposition ("dagger into her heart", "quarterstaff against his knees") in a clause that does not lower,
   sheathe, drop, hold, raise, keep or point it. Spells and features still declare by their name ("Sacred flame on
   Lady Sabine!"). `spoken_names(attacks)` parts a figure's attacks for the callers (`game/dm/acts/attack.py`,
   `game/dm/missed.py`); the repair round says "struck with dagger" for a weapon, "cast" only for a spell. "hurl /
   fling ... at" and "dash the ... at / in / into" are attack words. Tests: the play's exact line and 15 more
   peaceful lines, 13 real blows, and two whole answers (`tests/dm/test_declares_peace.py`).
2. **A creature leaves a fight in its own words** (`game/rules/defeat.py` `own_words`, `own_of`, `said(status, own)`).
   Nothing in code stopped the catch in a slay fight once Lady Sabine was a creature (play1's Sabine was a `person`,
   whom `catchable` refuses; play2's save already had `night-bride`): the catch rests her, the fight ends when no
   foe stands, as in the first campaign. What was missing were her words: a person may say `"gone": {"slain": "...",
   "rested": "..."}`, used in the DM's facts (blows, spells), the aftermath, the BOARD's gone row and the lint
   (`game/dm/scene.py` `gone_own`); check `game/content/check_gone.py`. Sabine: slain "is destroyed: she falls and
   fades to nothing", rested "is gone for good: she has fled the crypt and the valley" (a bargain and a trick are
   both `rested`, so the words fit both). Tests `tests/table/test_gone_words.py`.
3. **The story moves a person, in code** (`game/rules/story_moves.py`, `game/table/stage_story_moves.py`, called in
   `game/table/jobs.py` settle right after quests finish). `"moves": [{"when": {"quest"}, "zone", "cell"}]`: once,
   kept in `Game.moved` ("<person>:<n>"); seen by a hero the figure walks out by the nearest way out (one into the
   move's zone first, open before closed) and the `flee` cue shows it; unseen it goes at once; either way a quiet
   `story_move` beat (`{"what", "who", "zone", "cell"}`, added to the quiet list of `web/js/board/figures/cues.json`);
   a figure already in that zone (it fled there) is not moved; the BOARD says "went to <zone>; not here". A cutscene's
   `when` takes `"in": "<zone>"` (`game/table/triggers.py`). Checks: `game/content/check_moves.py` (a quest of the
   act, a built zone of the act not their own, a square a figure may stop on that no person of the act stands on),
   `check_progress.py` (`in` names a zone of the act), `check_board.py` (a scene's zone is its `in`; a speaker
   stands there by their place, a move or a flee). Sabine moves to AO8 when "The guest at the inn" is done; "The crypt
   opens" plays only in `churchyard`; the house rule no longer asks the DM to flee her. Tests
   `tests/table/test_story_moves.py`, `tests/content/test_check_moves.py`.
4. **A mature act names no child** (`game/dm/lint_adults.py`, called for every say in `game/dm/lint.py`): a line with
   one of the child words of `game/content/check_adults.py` (`CHILD`; not the ages in years: "seven winters ago" is a
   time) is refused: "'child': every character in this story is an adult, and nobody speaks of a child: say it
   another way, or leave it out." Tests on the fixture content with a rating (`tests/dm/test_lint_adults.py`). In
   the play it refused a "girl" in the crypt scene's beat and the repair mended it.
5. **Small truths.**
   - (a) A creature that lets go of its weapon strikes bare-handed (`game/rules/disarm.py`, from
     `game/rules/items.py drop`): its attack named by the item (`"greataxe"`) becomes the SRD 5.2.1 Unarmed Strike,
     the same attack bonus, 1 + its damage bonus bludgeoning (Bartos: +3, 3). Heroes are left to their sheet.
   - (b) Holy water (`game/rules/flasks.py`): an item's `stats.thrown_at` `{"tags", "damage", "type", "range"}`; a hero
     who holds or carries it has the attack `holy-water-flask` (ranged, Dexterity and proficiency, 4 squares); the
     damage lands only on a kind with one of the tags; the flask is used up, hit or miss (hooks in
     `game/rules/attack.py` and `game/rules/sheet.py`). `content/catalog/kinds.json`: `"tags": ["undead"]` for
     risen-dead, risen-pale, grave-brute, night-bride; `items.json` holy-water `"stats": {"thrown_at": {"tags":
     ["fiend", "undead"], "damage": "2d8", "type": "radiant", "range": 4}}`. Check `game/content/check_flasks.py`.
   - (c) `tools.odds --campaign`: `--level <n>`, `--heroes <n>` (1: each hero alone) or one or two ids,
     `--friends <id,...>`, `--moved` (`tools/odds_party.py`). The output is as before when none is given.
   - (d) The server's words for the levels (`game/state/romance.py` HEATS, `game/content/mature.py` AGREEMENT) say
     what the DM is told: Explicit "is played openly and at length, in plain explicit words; it never cuts away";
     Veiled "one line, then it cuts away" (`tests/state/test_heat_words.py`).
   - (e) No voice plays for a watcher who has not agreed: `web/js/play/voice-gate.js` (new) wraps `voice.playLine`
     in `web/js/main.js` and drops a line's clips while `body.watch-gated` is set; the line keeps its time as text.
6. **The ground past a map's edge** (`web/js/board/ground-beyond.js`, new; the shader's `beyond` uniform in
   `web/js/board/ground.js`): a zone's `"diorama": {"beyond": "plain"}` draws plain ground past the edge, the mean of
   the painting's outer ring of pixels darkened to 0.6, blended in over half a square, no mirrored picture.
   `churchyard` and `karnholt` use it (Karnholt showed the same fault: a mirrored outline of the inn's floor past the
   west edge and a mirror seam in the snow); the first campaign's zones are unchanged. Check
   `game/content/check_beyond.py`.
7. **Friends who fight** (`game/rules/allies.py`; `game/rules/fight.py` start and join; `game/rules/tactics.py`
   `against`; `game/table/creature_mind.py`). A friend who follows the party and has attacks (not the companion, not
   spared) is in the order on the party's side, its turn played by `creatures.run` through the same tactics (it goes
   for the foes of the fight; the foes may go for it), never moved by the DM out of turn (the walk act's
   `fighting_out_of_turn`), down at 0 HP, at 1 HP when the fight ends. The party is beaten when no hero stands.
   Tests `tests/rules/test_allies.py`. The odds below.
8. **The lord at the door fired late.** Why (beats 169 to 229 of play1): an ambient life walk had taken Abram from
   his post L12 to I11, five squares from where Nina's walk ended (N12): not met. The next life round walked him back
   within four squares, but nothing looked at the triggers after a life round, so the scene waited for her next,
   empty, walk. Now `Life._notice` (`game/table/life.py`) runs the `life_noticed` job when a meeting is due after a
   round, and its settle plays it. Tests `tests/table/test_meet_late.py`.

## Edits to the shared content files (each read again just before, exact text edits)

- `content/worlds/karnholt-vale/acts/the-invitation.json`: Sabine's `"gone"` (after `"boss": true`) and `"moves"`
  (before `"flees"`); the cutscene `crypt-opens`' `when` gained `"in": "churchyard"`; the house rule "Lady Sabine has
  no reflection. Once the mirror shows her, she is struck, or Pell's key is taken, she leaves the inn for her crypt
  (flee sabine). There she is the last foe: ..." is now "Lady Sabine has no reflection. In her crypt she is the last
  foe: beaten, bargained with, or driven off by mirror, holy water or dawn."
- `content/worlds/karnholt-vale/zones/churchyard.json` and `karnholt.json`: `"beyond": "plain"` after the
  `diorama`'s `"lighting"` line.
- `content/catalog/kinds.json`: `"tags": ["undead"],` after the `"type": "undead",` line of the four kinds.
- `content/catalog/items.json`: `holy-water`'s `"stats": {}` became its `thrown_at`.
- Outside the list, one line each: `web/js/board/figures/cues.json` (the quiet name `story_move`: the stagehand
  refuses an unlisted state beat); `tests/rules/test_fight.py` (the fixture's Folio, a companion, gets
  `attacks=[]`, as the real Folio has: with the board's default claws he would now fight);
  `tests/table/test_table_triggers.py` (the registry has `in`). New page files: `web/js/play/voice-gate.js`,
  `web/js/board/ground-beyond.js` (each one feature; `main.js` and `ground.js` only call them).

## The odds of Sabine's fight (piece 7)

`uv run python -m tools.odds --campaign the-invitation --foes sabine --moved --level 3 [--friends luca | --heroes 1]
--all-levels --opening both --policy both --fights 300` (every pair of the seven ready heroes, or each alone; Sabine in
her crypt at AO8 on the foe side, AC 13, 34 HP, claws +5 1d8+3 as the act writes them; Luca 13 HP, longsword).
Cells: worst line / median line, win %. Full lines: `recordings/crypt-fixes/odds/sabine-l3-pair.txt`,
`sabine-l3-pair-luca.txt`, `sabine-l3-alone.txt`. No number of the act was changed.

| level | opening | policy | two heroes | two heroes + Luca | one hero |
| --- | --- | --- | --- | --- | --- |
| story | blow | plain | 75.0 / 100.0 | 98.3 / 100.0 | 3.7 / 36.0 |
| story | blow | best | 99.0 / 100.0 | 100.0 / 100.0 | 29.3 / 78.7 |
| story | saw | plain | 67.0 / 100.0 | 98.7 / 100.0 | 3.0 / 32.0 |
| story | saw | best | 96.7 / 100.0 | 100.0 / 100.0 | 25.0 / 69.3 |
| easy | blow | plain | 36.0 / 100.0 | 89.0 / 100.0 | 0.3 / 9.7 |
| easy | blow | best | 78.0 / 100.0 | 97.3 / 100.0 | 4.7 / 57.7 |
| easy | saw | plain | 21.7 / 99.7 | 85.7 / 100.0 | 0.0 / 5.0 |
| easy | saw | best | 80.3 / 99.7 | 98.7 / 100.0 | 3.0 / 39.7 |
| standard | blow | plain | 13.3 / 98.7 | 69.3 / 100.0 | 0.3 / 2.3 |
| standard | blow | best | 38.0 / 99.0 | 87.7 / 100.0 | 0.3 / 48.7 |
| standard | saw | plain | 11.0 / 98.7 | 60.7 / 100.0 | 0.0 / 2.7 |
| standard | saw | best | 47.3 / 98.7 | 94.0 / 100.0 | 0.3 / 23.0 |
| hard | blow | plain | 2.0 / 95.7 | 39.0 / 99.7 | 0.0 / 1.0 |
| hard | blow | best | 14.0 / 93.0 | 48.7 / 99.7 | 0.0 / 38.0 |
| hard | saw | plain | 3.0 / 93.0 | 28.3 / 99.3 | 0.0 / 0.3 |
| hard | saw | best | 17.3 / 93.0 | 65.3 / 99.7 | 0.0 / 12.0 |

The worst pair is still the two wizards with quarterstaffs (Roman and Pyrrick, plain). Luca lifts the worst pair a
lot (standard saw plain 11 to 61%) and leaves the median at 100%. A lone level-3 hero mostly loses: the median lone
hero wins 2 to 3% at standard (plain), 23 to 49% with spells; the worst is Pyrrick plain or Nina with spells (0 to 0.3%).

## Checks (real output)

```
uv run python -m game.content check                                   The content is sound.
nice -n 19 uv run pytest -q -p no:cacheprovider                       2919 passed in 57.88s
nice -n 19 node --test --test-concurrency=2 "tests/js/*.test.mjs"     tests 1652, pass 1652, fail 0
uv run ruff format --check <the 57 Python files I changed or added>   57 files already formatted
uv run ruff check <the same>                                          All checks passed!
npx eslint <the 6 page and test files>                                (no output: clean)
npx prettier --check <the same>                                       All matched files use Prettier code style!
```

The first run of the whole suite found 30 failures in `tests/rules/test_fight.py` and `test_rematch.py`: their
fixture's Folio had the board's default claws and so fought (piece 7); fixed in the fixture, as above. No failure in
a file that is not mine.

The first campaign's two prompts, built by `HEAD`'s `game`, `content`, `tests` and `cues.json` (`git archive`) and by
this tree, `cmp`: identical. Thimblewick, Roman L23, Nina J23, Nib caught: 14824 bytes; the Underburrow, Roman F5,
Nina G5: 12190 bytes. The Invitation's prompt differs from `HEAD` by the Sabine house rule above and by the other
agent's work (its rating and mature block, "There are no children in this valley" gone from a rule).

## The look (piece 6)

`web/dev/board.html?zone=churchyard&world=karnholt-vale` on my game server (port 8819), the headless screen on the test machine
(9413), muted: `recordings/crypt-fixes/g-churchyard-y0.png`, `-y90.png`, `-y180.png`, `-y270.png` (AO8 from the four
sides), `g-churchyard-ne-close.png` (the mausoleum's north-east corner, close); against the builder's
`recordings/churchyard/b2-maus-n.png` and `b2-maus-e.png` (the stone floor mirrored past the walls) the ground past
the north and east edges is now plain dark blue-grey. Karnholt before: `g-karnholt-before-y0..270.png`,
`g-karnholt-inn-west.png` (the mirrored outline of the inn's floor past the west edge); after:
`g-karnholt-after-y0..270.png`, `g-karnholt-inn-west-after.png`. `logs`: `[]` on both pages.

## The play (two seats, GLM, port 8819)

From the builder's play1 save (`recordings/churchyard/play1/saves/current.json`) set back to the crypt
(`recordings/crypt-fixes/play/saves/current.json`): Sabine at AO8, 34 HP, neutral; "The Varga crypt" and "The
Invitation" open, the last two cutscenes not played; Krug and Nina outside the crypt door; Luca with the party
(friend, follows). Host on the muted headless screen and by the API, guest by the API with its stream open
(`recordings/crypt-fixes/work/drive.py`). Beats: `recordings/crypt-fixes/play/beats.jsonl`; log `server.log`.

1. Nina walks into the crypt: "The crypt opens" plays in the churchyard (the lint refused a "girl" in the DM's beat;
   the repair mended it).
2. Krug walks in and strikes Sabine (hit, 9): a fight, order Krug, Luca, Nina, Sabine. Krug ends his turn: Luca's
   turn by code, he steps up beside her and swings his longsword (a miss), and the DM tells it
   (`c02-luca-in-the-fight.png`: his green ring beside hers in the crypt, the strip with his "C").
3. Nina: "I step aside from the door and lower my dagger. Go, then". No attack step was asked for or rolled (in play1
   the repair round asked for "cast dagger"). The DM tried to catch her: refused, "Lady Sabine cannot be caught": the
   play1 save still had her old kind `person`. I gave the saved Sabine her current kind and restarted.
4. Nina: "I step aside from the door and lower my dagger. Go, then. We take your bargain, Lady Sabine: every door of
   his castle, and you leave this valley tonight." The DM's `catch` with `befriend`: the `rested` cue, `fight_over`,
   the aftermath told ("She is gone up the stair and into the snow, and the candle stubs burn small around the empty
   coffin."; Luca: "You let her walk. ..."). No attack roll (`c04-bargain.png`: Krug, Nina and Luca in the empty
   crypt).

Everything I started was stopped: the play and look servers (by their PID files), the headless screen 9413, its SSH
forward. Another agent's devserve on 8818 was left running, so my server used 8819 (the brief said 8818).

## Decisions

- **Weapons and spells part in `declares`**: a spell's or a feature's name still declares (the first campaign's
  "Magic missile at Gorp!"); a weapon's only when aimed. `missed.py` asks for the step only on those terms.
- **A bargain is `rested`**: the slay mode keeps two statuses; the act's words for `rested` must fit a trick too.
- **A story move runs once and skips a figure already in its zone** (it got there by its flee), and a move to the
  person's own act zone is refused by the check (a walk within a zone is not this rule).
- **The way out** is the nearest exit leading to the move's zone, else the nearest; open before closed.
- **The DM's fact of a move is the BOARD row** ("went to The churchyard; not here"): settle makes no DM call.
- **The adult lint reads the child words only**, not ages in years ("seven winters ago" would be refused).
- **Holy water follows the brief**: a ranged attack, Dexterity and proficiency. SRD 5.2.1's own text is a
  Dexterity saving throw (DC 8 + Dexterity + proficiency) for 2d8 radiant; the lead may change `flasks.py` to a save.
  A flask in the pack is thrown from it with no draw.
- **Unarmed numbers**: the weapon's attack bonus kept, damage 1 + the weapon's damage bonus. A kind spawned with no
  weapon in hand now strikes bare-handed (the board shows no weapon either). A creature that picks its weapon up
  again does not get the weapon attack back (creatures never pick up today).
- **Foes may go for a fighting friend**, and the party is beaten when no hero stands, whoever else does.
- **`--moved` lets a neutral foe fight** (as a blow makes it a foe); without it a neutral is still refused.
- **Karnholt got plain ground too** (the mirrored inn outline); its edge now reads as a lighter band round the board.
- **New files for the page parts** (`voice-gate.js`, `ground-beyond.js`) so that `main.js` and `ground.js` change by
  a call each and the parts have node tests.
- **Port 8819** for my server (8818 was busy with another agent's devserve).

## Not finished, or still wrong

- After the bargain the DM had Sabine speak after its own `catch` step; those lines were refused ("not here") and the
  reply was cut there, so its `quest` step for "The Varga crypt" was lost and the quest stayed open. The ways text
  says to finish the quest after the catch; a rule that lets a creature's last words come before its catch, or the
  catch act telling the DM to speak first, would help (not done).
- The `rested` cue still shows a pale light rising for a bargain or a flight (the words are hers now; the picture is
  the laying to rest).
- The holy water's attack is a ranged attack, not the SRD 5.2.1 save (above). Not played on two seats; tested only.
- Holy water, disarm and the story move were not seen in this short play (tests only); Sabine was already in her
  crypt in the save.
- Karnholt's plain edge band reads lighter than the mirrored snow did; a darker factor for snowy borders is a taste
  call for the owner.
- `join_party` still refuses a posted figure, so Abram cannot fight beside the party (not in this package).
- The play1 save's Sabine was a `person`: an old save keeps its figures' kinds; a game in play does not take the
  content's new kind (as numbers, lesson 39).
