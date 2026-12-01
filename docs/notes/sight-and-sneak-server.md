# Sight cones and Sneak: the server half (2026-11-17)

The build of docs/sight-and-sneak.md sections 1 to 4 (the lead's design; the owner chose "By the book" for the
opening blow and "Sneak toggle" for sneaking). The screen half (section 5) is another agent's.

## What was built

| Part | Where |
|---|---|
| The cone: `bearing`, `in_cone` | `game/rules/cone.py` |
| The one rule: `notices(zone, fig, cell, doors, sneaking)`, `HEARING = 2`, `near(sight)` | `game/rules/notice_rule.py` |
| Its users: the notice after a walk, where a walk stops, Hide (and a foe finding a hidden hero), the opening blow | `game/rules/notice.py`, `watch.py`, `hide.py`, `opening.py` |
| `Figure.cone` (180), `Figure.blindsight` (0), `Figure.sneaking` (false), `Fight.unseen` ({}) | `game/state/model.py` (saved; an old save loads the defaults) |
| A person's `facing` and `cone`, a kind's `cone` and `blindsight` | `game/content/load.py`, `game/table/cast.py`, check in `game/content/check_sight.py` |
| The opening blow: "Unseen: advantage", the watch surprised | `game/rules/opening.py`, `attack_edges.py`, `riders.py` (used up), `initiative.py`, `fight.py`, `game/table/stage_attack.py` |
| `POST /api/sneak {seat, on}` | `game/table/sneak.py` (state beat `{"what": "sneak", "who", "on"}`, `cue_names.TABLE`) |
| `sneaking` on every hero figure in the snapshot | `game/state/view.py` |
| "(sneaking)" after a sneaking hero's name on the BOARD | `game/dm/board_text.py` |
| A sneaking hero's walk cue carries `"sneak": true` | `game/table/stage_moves.py`, `stagehand.py` |
| `GET /api/watch?id=<figure>` | `game/rules/watch_area.py` (the answer), `game/table/watch_read.py` (who may read), `Table.watch`, `game/server/http.py` |
| Facings: Nib 0, Gorp 315, Grand Pie 0, Wobbler 270 | `content/worlds/dappled-downs/acts/runaway-bestiary.json` |

To keep files under 300 lines: the seat-command helpers moved from `game/table/commands.py` to
`game/table/command_kit.py` (public names; the commands are unchanged), the request-body helpers from
`game/server/http.py` to `game/server/bodies.py`, and the log line of a command from `game/table/table.py` to
`game/table/brief.py`.

## Decisions (made by the SRD 5.2.1 and the design, written down as the brief asks)

1. **Blindsight never reaches past the figure's `sight`** (a deviation from "notices all round within its
   blindsight radius"). The gelatinous cube's kind has blindsight 12 (60 ft); the Underburrow's light is 5. At 12
   the Wobbler would notice a hero on the far end of the toll bridge, out of the party's sight: the fight would start
   with a foe the board does not show and the DM may not name (CLAUDE.md rule 1). Capped at its sight (4), it
   notices all round within 4, as it did before, and sneaking does not help against it (blindsight is not hearing).
   To give it more, give the Wobbler a bigger `sight` in the act and check the Underburrow with two seats.
2. **Blindsight ignores sneaking**: it is not sight or hearing a quiet step can slip past.
3. **The opening blow is judged where the hero stands when the attack is given**, before the attack's own step into
   reach (the design: "as the hero stands now, sneaking or not"). Only the target's notice counts; all foes of its
   watch are surprised (the design: "the foes of that watch"). A neutral struck unawares counts too (its watch is its
   group or itself), since the blow makes it a foe.
4. **"Any entry with an attack roll"**: a weapon or a spell whose `roll` is `attack` (Fire Bolt, a ray: the first
   attack roll only). A save spell, a sure hit (Magic Missile), a heal or a feature gets nothing. The advantage is
   one roll: used up at that roll (`riders.used_edges`) and in any case at the end of the opener's turn
   (`fight.begin_turn`). Extra Attack's second swing has no advantage (the foe knows now).
5. **Hide and a foe finding a hidden hero use the same rule** with the hero's `sneaking` (always false in a fight):
   a foe within 2 squares hears the hero, so Hide is refused there (before: within 4 all round).
6. **Sneak** needs the seat's owner and an open floor, like a walk (so no job holds an older copy of the game); it
   does not end a rest (only a deed does). Turning it off where a hostile on watch now notices the hero is noticed at
   once (the `after_move` job, as after a walk), so standing still and stopping sneaking in front of a kobold starts
   the fight. `on` must be a JSON boolean (400 otherwise).
7. **`/api/watch`** lists only squares a hero could stand on (`Zone.walkable`): a wall square is never tinted.
   `walks` uses the game's own search: locked shut doors and the figures opposed to it block, its own side may be
   passed but not stood on, an unlocked door opens on the way (as its own walk does), rough ground costs 2. The
   hearing ring is part of `sees` (where a hero walking normally would be noticed). Both are row by row, `[x, y]`.
   A player with no seat who is not the host gets 403. A figure that is not in the party's sight now (or a hero, or
   no figure, or no game in play) is 404 "Not in sight.".
8. **Placed figures face south (180)** when their entry gives no `facing`, as `Figure.facing` did; the act gives
   the four foes facings:
   - **Nib, 0 (north)**: he stands just inside the gap (J22..L22) in the north wall of the old well's yard and
     watches Well Lane, where the heroes come from; the well he flees down is behind him. With his cone 180 the squares north of him are
     what his old circle covered, so the slice's walk is noticed as before (Nina stops at [10, 18], 4 squares in
     front of him: `tests/table/test_slice_notice.py`).
   - **Gorp, 315 (north-west)**: he watches Nib (he repeats Nib's last word) and the gap past him.
   - **Grand Pie, 0**: on the judging dais, facing the tent's way in (the north gap; the back flap is behind it).
   - **Wobbler, 270 (west)**: down its tunnel toward the toll bridge, the way the heroes come (cosmetic while its
     blindsight equals its sight).
9. **Old tests that assumed a circle**: two blows of `tests/table/test_stagehand_attack.py` were struck from Nib's
   blind side. `test_a_far_blow_closes_in_first` moved Roman from H24 to H23 (in Nib's cone, an ordinary opening: the
   test is about closing in); `test_a_refused_blow_leaves_no_fight_and_no_events` keeps its board and gets the two
   extra initiative dice the surprised thieves now roll (the test is about the refusal).

## The odds

`tools.odds` starts its fights with `game/rules/fight.start` and `resolve` directly, so it models neither the
surprise nor the unseen advantage: its "blow" opening (the walk stopped one square short of being seen, then the
nearest hero strikes) is in the real game now an unseen blow with advantage on a surprised watch, so the real
game's blow opening is a little easier than that line says. The walks themselves stop where they did (the squares
north of Nib are in his cone), so the numbers do not move. The tool was not changed.

Counted after the change (2026-11-18, seed 1, 20000 fights a line): the first 5 lines are exactly the baseline of
docs/notes/rules-and-state.md (story saw 99.9%, blow 100.0%, rematch 99.0%; easy saw 98.7%, blow 99.6%), the same
dice down to the rounds and the heroes down. The lead stopped the run there at the owner's word (it was slow, 18
minutes for 5 of 12 lines); with the same seed an exact match means the simulated fights are unchanged.

## Nib's watch in the real game (GET /api/watch)

At the start of play (heroes on the spawns in the tower) Nib is not in sight: 404 `{"error": "Not in sight."}`.
After the slice's second walk (Roman out of the tower at [10, 17]; not noticed yet): 19 `sees`, 6 `sneak`, 56
`walks` (printed by a script on the real content: the heroes on the spawns, Folio where the act puts him, the
slice's walks, `game/table/watch_read.py watch`).
