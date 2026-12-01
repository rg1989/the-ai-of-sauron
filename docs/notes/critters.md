# Critters: notes

Round 1 of docs/decisions.md (section 7): rats and frogs that live on the board. They are decoration, not figures:
no state, no hover, no pick, they never block a square and the DM's BOARD rows never name them. Each screen draws
and moves them itself.

## Files

- Content: `content/catalog/critters.json` (rat and frog: `file`, `size` in squares, `front`, `moves`, `on`,
  `near`, `clips`); a zone lists `"critters": {"<kind>": <count>}` (Thimblewick: 4 rats, 5 frogs; the
  Underburrow: 6 rats).
- Server: `game/content/critters.py` (the catalogue, a zone's list, `ground_of`), `game/content/check_critters.py`
  (an unknown kind, a missing file or clip, a way of moving the board does not play, a zone with no ground for its
  kind: each is an error at load, rule 2), the lint rule in `game/dm/scene.py` (a kind the zone lists counts as
  living words: "a rat scurries past" is allowed in Thimblewick).
- Board: `web/js/board/critters/` (`place.js` where they start, `ground.js` where they may be, `life.js` how they
  move, `body.js` the model and its clips, `index.js` the group on the board), `web/js/ui/board-critters.js` (the
  wiring to the board view). Probe: `dm.critters()` -> `[{id, kind, x, z, moving, shown}]`.
- Models: Rat and Frog by Quaternius (Poly Pizza, CC0 1.0), as they came, in
  `art/vendor/polypizza-quaternius-animals/` (git-ignored) with `SOURCE.txt`; `docs/CREDITS.md` "Critters (CC0)".
  Only these two, at the owner's word: "stop looking for critters the two we have are enough". Butterflies and
  crows are not in the catalogue.
- Tests: `tests/content/test_critters.py`, `tests/dm/test_dm_lint_critters.py`, `tests/js/critters.test.mjs`.

## How they live

- Placed from a seed of the game id and the zone, on squares of their `on` ground outside every building box and
  off every blocked square; they rest beside a `near` tile (a rat by a wall, a barrel or a crate; a frog by water).
- Moved on the wall clock: each critter's choices are seeded by its own salt and its time slot (3 to 7 s for a rat,
  5 to 11 s for a frog), so every screen picks the same next spot at the same moment.
- Within 3 squares of a hero each one flees (a rat runs up to 6 squares for cover, a frog hops up to 3.5 squares).
  A hero counts at the middle of its square, and its haunt (where it was placed) never moves: once the heroes are
  gone it wanders back, and it never wanders to a spot by a hero.
- The whole group hides while a fight is on, and shows again when it ends.
- In the fog they are lit like the ground under them (the room light), so an unseen critter stays dark.

## Seen on two screens (2026-11-18, game g-20261118-100728, port 8820)

- Both screens place the same critters on the same spots and move them alike: sampled every 6 s, the same
  positions (a moving rat differs by the 0.1 s between the two reads).
- A rat that Nina walked at fled to the same spot on both screens (38.6, 12.25), and both screens showed it there
  (`recordings/critters/10-rat-after-{host,guest}.png`).
- In the fight with Nib and Gorp both screens reported every critter `shown: false`; after the fight `true`.
- Size: a rat is about a third of a square with its tail, a frog about a fifth; beside the halfling heroes they
  read as a big rat and a big frog, small enough to stay decoration (`11-frog-by-nina-host.png`, `06-rats-host.png`).

## Decisions taken

1. **A hero counts at the middle of its square** (life.js `stepLife`). Seen live: the two screens draw a walking
   hero a fraction of a square apart (each its own frame), and a rat fled east on one screen and north on the
   other. Both screens agree on the hero's square, so the flight is now the same.
2. **A flight does not move the haunt.** Before, the flight's end became the critter's home, so two screens that
   differed after a flight (they play a hero's walk a moment apart) never met again. Now it wanders back to where
   it was placed once no hero is near, the same way on both screens, and never toward a hero (it would only flee
   again).
3. **`dm.critters()` says `shown`** so a check can see that they hide in a fight without a screenshot.

## Not done, on purpose

- No critter in the Underburrow was looked at on screen in this round (the rats there use the same code and
  ground rules as Thimblewick's).
- Two screens on machines whose clocks differ by more than a second would move critters at different moments;
  every screen of a game here runs on one machine or a synced clock.
