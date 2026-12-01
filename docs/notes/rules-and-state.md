# Rules and state (Python): notes

Files: `game/rules/*.py`, `game/state/store.py`, `game/state/view.py`, `tests/rules/`, `tests/state/` (182 tests).
All rules are pure functions over `Game` + `Content`; every die takes an injectable `rng` (anything with
`randint`), default `secrets.SystemRandom()`. **A refusal is a `str` a player can read; success is anything else.**
Callers test `isinstance(result, str)`. Nothing is changed when a call refuses.

## Added to the shared models (additive, with defaults)

- `Zone.under_sets: frozenset`: every square under a set piece, blocking or not (the content package fills it).
- `Fight.inits: dict[str, int]`: initiative totals, so a joiner is slotted by total.
- `Game.ground_made: int`: ground items made so far; ids `g1, g2, ...` are never reused after a pick-up.

## Interfaces

| Module | Function | Returns |
|---|---|---|
| dice | `roll(expr, rng=None, crit=False)` | `{"expr","rolls","bonus","total"}`; "NdM±K" or a flat int; crit doubles dice; total >= 0; ValueError on a bad expr |
| dice | `d20(rng=None, adv=False, dis=False)` | `(kept, rolls)`; both flags: one die |
| dice | `check(bonus, dc, rng=None, adv=False, dis=False)` | `{"rolls","natural","bonus","total","dc","adv","dis","success"}` |
| dice | `attack_roll(to_hit, damage, target_ac, rng=None, adv=False, dis=False, crit_on=20)` | `{... "target_ac","hit","crit","damage": roll() or None}` |
| grid | `cell_name((x,y))`, `parse_cell("J26")`, `distance`, `adjacent`, `facing(a,b)`, `line(a,b)`, `line_of_sight(zone,a,b,open_doors)` | facing: 0 north, 90 east, 180 south |
| path | `search(zone, start, budget, foes=, closed=) -> (cost, came)`, `route(came, start, goal)` | Dijkstra, 8 ways, rough 2, no corner cutting |
| walk | `walk(game, content, figure_id, goal, budget=40)` | `(path, cost)`; moves, faces, opens doors. `goal`: cell, cell name or figure id |
| walk | `follow(game, content, hero_id)` | `[(figure_id, path)]` of the `follows == "party"` figures that moved |
| walk | `free_spots(game, zone, around, ignore=())` | free squares nearest `around` by path |
| fight | `start(game, content, foe_ids, rng=None, opener=None)` | the `Fight` (also `game.fight`) |
| fight | `begin_turn(game)`, `end_turn(game) -> Figure or None`, `use_action(game)`, `spent(game) -> bool` | |
| fight | `foes_left(game)`, `heroes_left(game)` -> ids; `finish(game)`; `join(game, fid, rng=None) -> bool` | |
| fight | `step(game, content, figure_id, goal)` | in a fight: current only, within and spending `move_left`; outside: `walk` |
| attack | `resolve(game, content, attacker_id, target_id, attack_id=None, rng=None, on_event=None)` | dict below |
| catch | `catch(game, content, figure_id, on_event=None)`; `catchable(content, fig)` | `[("drop", gid)..., ("caught", id)]`; catchable: kind in `content.kinds`, side not hero/friend |
| events | `Events(on_event)`: `told(event)` records and tells the hook; `told.list` | the shared recorder |
| checks | `check(figure, stat, dc, rng=None, adv=False, dis=False)`; `stat_key(stat)` | dice.check fields + `"who","stat","kind"`; ValueError on an unknown stat |
| tactics | `plan(game, content, creature_id)`; `run(game, content, creature_id, rng=None, on_event=None)` | see below |
| travel | `party_travel(game, content, exit_cell)` | `[(figure_id, cell)]`; sets `game.zone` |
| notice | `noticed(game, content)` | group names, nearest first (the caller appends to `game.noticed`) |
| items | `drop(game, fid, hand) -> GroundItem`; `pick_up(game, fid, gid) -> (hand, Held)`; `give(game, from, to, hand) -> (hand, Held)` | |
| store | `save(game, path)` (temp file + `os.replace`), `load(path) -> Game`, `game_from(dict)` | |
| view | `snapshot(game, content, floor, online_players) -> dict` | docs/contracts.md section 2 |

`resolve` result: `{"by","target","attack","use","kind","roll","hit","crit","damage","adv","dis","events"}`,
events in order: `("step", path)` (closed in), `("hit"|"miss", target)`, `("drop", gid)`..., `("caught"|"down", id)`.

**`on_event`** (resolve, catch, tactics.run): a callable told each event right after its change is made (after the
step: moved; after "hit": hp lowered, still holding; after each "drop": that hand empty, the ground item made; after
"caught": status "caught", page home; after "down": `down` True). A refusal tells nothing. `tactics.run` tells its
moves as `("walk", id, path)` / `("flee", id, path, exit_cell)` and passes the hook to `resolve` for the blow.

`tactics.plan` steps: `[("flee", path, exit_cell)]`, or `[("walk", path)?, ("attack", hero_id, attack_id)?]`, or `[]`.
`tactics.run` events: `("flee", id, path, exit_cell)` (it left the zone), `("walk", id, path)`, `("attack", result)`.
`run` never ends the turn; the caller calls `fight.end_turn`.

## Rules as built (decisions)

- Sides: heroes and friends against foes; neutral figures are against nobody (can be passed, never stood on).
  Foes' squares block a walk; anyone else's can be passed but not stood on. Down figures still take their square.
- A walk never ends on an exit, a set square (`under_sets` or `blocked`) or someone's square. Such a goal means the
  free square beside it that can be reached (none: the next ring, at most 3 away), the cheaper walk in that ring,
  chosen BEFORE the budget is looked at; a walk costing more is refused by the goal's name: "Nib is out of reach."
  / "J26 is out of reach." (no partial walks; creatures use `walk.toward`/`cut`). The old well: I24 on the real
  map. Own square: "You are already there.". A shut locked door: "The bakery's door is locked." (only when no
  other way exists). Every door on the path opens whole (all its squares open).
- `game.doors_open` holds cells with no zone (the shared type); the snapshot lists only this zone's door cells.
- Fight members: every standing hero on `game.zone` plus the named foes; a named neutral becomes a foe; friends
  (Folio) stay out. Initiative rolls: heroes by seat, then foes as named. Ties: heroes first, then that order.
- The opener goes to the front of the order; `start` begins its turn, so the caller resolves the opening attack.
- `resolve` attacks only across sides: "Folio is on Roman's side." (same team), "Maple is not Roman's foe."
  (a neutral; a fight that names it makes it a foe first, as the attack command outside a fight does).
- `resolve` in a fight: only the current figure, once per turn (it sets `action_used`). Melee out of reach closes
  in only on the attacker's own turn, within `move_left`; outside a fight a far melee target is refused ("Nib is
  out of reach."), so start the fight first. Ranged (`kind` "ranged"/"spell") needs `range` (0: `reach`) and a
  clear line; disadvantage with an opposed figure beside the shooter. Pack tactics: `content.kinds[kind]["traits"]`
  contains "pack tactics" (any case).
- Damage: a creature (`catchable`) that takes damage > 0 drops its right-hand item (else left); at 0 HP it is
  caught (drops everything first, page once per kind). Anyone else at 0 HP (a hero, the companion, a person made a
  foe) is `down`: drops nothing, stays on the board, skipped in turns, not in `foes_left`; `finish` brings every
  down figure round at 1 HP. `catch` refuses heroes, the companion and persons: "Folio cannot be caught.".
- Tactics: flee (`content.act.people[id].flees`) as a dash of 2 x speed; at `to` it stands on the free square
  nearest `then.cell` in `then.zone` (status "here"; zone not built: "gone"); no way to run: it fights. Else the
  first attack that can hit a hero (beside one of its friends first, then the most hurt), else walk toward the
  hero it reaches soonest and attack if it got there. Posted: never walks. Only heroes are targets. A flee in a
  fight uses the action and all movement.
- Travel: heroes by seat, then followers, onto `free_spots` from the way back (the exit there whose `zone` is
  here, else `Exit.arrive`, else the first spawn). No distance check (the table's). Refusals: "Not while a fight
  is on.", `Exit.closed`, "The way to <label> is not open yet.", "There is no way out there.".
- Notice: Chebyshev <= 4 from a standing hero on `game.zone`, in that hero's line of sight, standing members with
  a group only. Pure: the caller records `game.noticed`.
- Checks: `Figure.checks` keys may be skill ids ("sleight_of_hand"), abilities ("dex") or "<ability> save" (any
  spacing/case; full ability names work). Missing skill or save: the ability's entry, else 0. No fuzzy matching.
- Give: the taker must stand within 1 square on the same zone with a free hand.

## For other packages

- Table: after a hero walk outside a fight call `walk.follow`; after each action call `fight.spent` and end the
  turn when it says so; loop creature turns with `tactics.run` + `fight.end_turn`; end the fight (`finish`) when
  `foes_left` or `heroes_left` is empty, or when `end_turn` returns None.
- Beat states (the stagehand): pass `on_event` and take `view.snapshot` of the working copy inside it, keeping
  `(event, state)` pairs; after `resolve` returns, put the roll beat (from `result["roll"]`) before the first
  hit/miss pair. Then the hit and drop beats show the creature still standing beside its pies, and the burst
  ("caught") beat's state is the first without it (integration.md section 2). `status` in a snapshot figure is
  always "here" (only standing figures are sent); it stays because contracts.md section 2 lists it.
- `view.snapshot` fills a held item's missing skin from `content.items[item]["skin"]`; `map.blocked` is
  `zone.blocked` as `[x, y]` row by row; `fight.speed` is the current figure's speed.

## Review findings (second pass), all fixed

1. Caught figure gone from every beat state: `on_event` (test_moments.py, test_view.py).
2. Figure goal beyond the budget became a partial walk: end chosen first, then refused by name (test_walk/fight).
3. No side check; anyone could be caught: `_sides`, `catchable`, persons go down (test_attack_sides.py).
   `catch` now takes `content` (nobody outside this package called it yet).

## Not done

- `path.search` calls `zone.walkable` about three times per neighbour; a whole-map search on Thimblewick (56 x 42)
  is the slow part of a walk whose goal is under a set (the well). A per-search walkable cache would help.
- Large creatures, opportunity attacks, conditions, damage types, Sneak Attack, multi-leg walks, `sheet.py`.
- No test against the real content; scratch probes on it: I15 opens whole, Folio follows, Nib flees down the
  well to the Underburrow, the party lands beside the ladder, a walk to the well ends at I24.

## Heroes first in a rematch (the owner, 2026-11-15: "Yes, heroes first")

- `Game.bested_by` (default empty, saved, not in the snapshot): the foes that beat the party in their last fight.
  `fight.finish` adds, when the party is beaten, every foe of the fight's order with side `foe` and status `here`
  (caught and gone foes are left out; a foe that fled to another zone is kept). A won fight leaves it as it was.
  Adding, not replacing: a foe that beat the party earlier and was not met since stays on the record.
- `fight.rematch(game, foe_ids)`: a foe named is on the record. `fight.start` then places every hero before every
  foe (each side by initiative), ignores `first`, still puts the `opener` first of all, and takes the foes of this
  fight off the record. All three starts (a walk into sight, a hero's blow, the DM's `fight` act) go through it.
- `jobs._noticed` asks `rematch` before the start (the start uses the record up) and passes the hero who is up to
  `telling.noticed(..., ready=name)`: the ask says the heroes are ready for them this time and act first, names
  that hero, and tells the DM never to say whose turn it is (`lint_turns` refuses "acts first"); no "strike at once".
  The creatures' runner needs no change: with a hero current, `creature_now` is false and `settle` waits.
- A hero's blow that opens a rematch tells the DM too (review finding): `stage_attack._open_fight` asks `rematch`
  before the start and the result carries `rematch: true`; `telling.after_blow` then adds `telling.READY` (the
  heroes are ready for them this time; never say whose turn it is). In the zone where the foes beat the party they
  cannot notice it again (`game.noticed` is cleared only on travel), so there a blow is the likeliest start. A
  rematch the DM starts with its own `fight` act tells it nothing: it chose that fight (SPEC section 8 says so).
- Tests: `tests/table/test_rematch_blow_told.py`, `tests/rules/test_rematch.py`,
  `tests/state/test_bested_by_saved.py`, `tests/table/test_rematch_table.py`
  (real content: lose on Well Lane, the thieves run down the well, the party follows, the thieves notice it).

## The odds of the first fight (tools/odds.py, 2026-11-15)

The question: the heroes lost the pie fight in one of the lead's two full runs; should the thieves be made easier
until two heroes who simply attack win about 9 fights in 10? The first count said roman+nina on Well Lane already
did; the review counted further (the rematch, every pair) and found lines below 9 in 10, so **Nib's and Gorp's own
numbers came down** in equal small steps (the owner: "weaken the enemies more and more"; lower the roll the heroes
need to hit, raise the roll the thieves need) to **hp 5, ac 7, claws -3, 1d3**. The act's words name no to-hit or
AC, so they stay true. **Correction (later the same day):** the act's own `stats` no longer hold AC 7 and claws -3.
Since the difficulty (the last section of this file) the act holds the numbers as written again (AC 12 from the
kobold kind, claws +2) and AC 7, claws -3 is what the level `story`, a new game's level, makes of them at each roll;
every count below at "ac 7, claws -3" is the count at `story`, roll for roll.

- **How to count:** `.venv/bin/python -m tools.odds` (roman+nina, both openings, both policies, 20000 fights a line;
  about 10 minutes). `--opening saw|blow|rematch|both|all`, `--policy plain|best|both`, `--heroes a,b`,
  `--all-pairs`, `--fights N`, `--seed S`. No DM, no network, no screen, nothing written; each line has its own
  `random.Random` seeded by the seed and the line's names, so the same seed gives the same count.
- **Faithful to the game:** the real content and every person of the act where it stands; the fight starts with
  `fight.start` (initiative), heroes play through `attack.resolve` (closing in) and `fight.step`, creatures through
  `tactics.run` (flee, walk, claw, pack tactics), turns end with `fight.end_turn`, the end is `creatures.over`.
  Openings (`tools/odds_setup.py`): **saw** is the slice bot's walks (Roman to I15 and K18, Nina toward L20: Nib
  sees her at K19 and acts first); **blow** is the same walks with the seen square undone (Nina at J18, out of
  sight) and the hero nearest a thief opening with a blow; **rematch** is the lost fight's sequel: the thieves on
  their flee landing in the Underburrow at full health (no flee rule there), the heroes through the well at half
  health, `bested_by` set, so the heroes act first. Policies (`tools/odds_policy.py`): **plain** goes for the
  nearest thief with the first attack on the sheet that reaches (walking up if it must); **best** finishes a hurt
  thief with magic missile while it has uses, else uses its spell attack, else plain. A win: a hero stands at the
  end (both caught, or one caught and the other fled down the well).
- **Speed:** a counted fight made about six whole-map searches of Thimblewick (the creatures' `best_end`). The walk
  search now works out each zone's steps once (`game/rules/path.py`, the "Not done" item above) and `best_end`
  looks only at the squares near the goal; costs and routes are the same as before
  (`tests/rules/test_path_same.py` keeps the old search as the oracle). About 8 ms a fight now (was about 30).
- **Why the lead's run was lost** (`recordings/mine/final2-lost-run/report.md`): both thieves went before the heroes, the
  slice bot spends the first two hero turns on a talk and a pass, and the thieves hit 6 of 6. A scratch count of
  that bot's play (two hero turns wasted, then best, 2000 fights) still won 96.3% (saw) and 95.3% (blow): bad luck.
- Tests: `tests/tools/test_odds.py` (same seed same count, every fight ends, who acts first in each opening, the
  policies' choices, the table, and the guard: roman+nina and the weakest pair, two wizards (ozzie+pyrrick), plain,
  win at least 90 of 100 in every opening, the rematch too, seed 2026). No clock in the guard: a wall-clock limit
  failed whenever other agents kept the machine busy (review finding), and the seeded counts are the same every run.

**Before** (ac 12, claws +2), as the tool printed it:

```
thieves: nib hp 5 ac 12 claws +2 1d3; gorp hp 5 ac 12 claws +2 1d3
20000 fights a line, seed 1
heroes                             opening  policy     win  rounds  a hero down
roman+nina                         saw      plain    96.1%    2.11        12.7%
roman+nina                         saw      best     99.4%    1.98         7.0%
roman+nina                         blow     plain    98.3%    1.87        14.3%
roman+nina                         blow     best     99.5%    1.64         3.2%
```

The rematch before (`--opening rematch`):

```
thieves: nib hp 5 ac 12 claws +2 1d3; gorp hp 5 ac 12 claws +2 1d3
20000 fights a line, seed 1
heroes                             opening  policy     win  rounds  a hero down
roman+nina                         rematch  plain    83.5%    2.94        43.6%
roman+nina                         rematch  best     93.8%    2.78        22.9%
```

Every pair before, plain, saw and blow, 1000 fights a line (`--all-pairs --policy plain --fights 1000`): the lines
below 95% and the summary, as printed (the hero column was widened afterwards for the long names):

```
roman+ozzie-puddlegum              saw      plain    85.7%    2.60        33.4%
roman+ozzie-puddlegum              blow     plain    89.7%    2.31        25.3%
roman+pyrrick-kettlescale          saw      plain    85.7%    2.60        33.0%
roman+pyrrick-kettlescale          blow     plain    90.1%    2.29        23.8%
ozzie-puddlegum+pyrrick-kettlescale saw      plain    86.9%    2.62        30.5%
ozzie-puddlegum+pyrrick-kettlescale blow     plain    90.2%    2.29        24.7%
worst line: roman+ozzie-puddlegum saw plain 85.7%; median line 99.9%
```

The steps (both numbers down by one each step; a scratch copy of content/ with only Nib's and Gorp's `ac` and
claws `to_hit` changed, counted with `tools.odds_fight.count`, plain, seed 1). The rematch of the wizard pairs
(roman is a wizard too) is the fight that falls short longest; the AC moves it, the to-hit hardly does (pack tactics
gives the thieves advantage, which blunts a lower to-hit):

```
ac  claws  fights  worst lines (every pair, saw, blow and rematch)
12  +2      300    roman+nina rematch 83.7% (roman+nina only)
11  +1      300    roman+pyrrick rematch 63.7%, roman+ozzie 67.0%, ozzie+pyrrick 69.3%, roman+nina 87.0%
10   0      300    roman+pyrrick rematch 74.3%, roman+ozzie 75.3%, ozzie+pyrrick 78.0%, next 91.3%
 9  -1     1000    wizard-pair rematches 79.9% to 80.5%
 8  -2     1000    wizard-pair rematches 85.2% to 86.5%
 8  -3     2000    wizard-pair rematches 87.8% to 89.5%
 7  -3     2000    wizard-pair rematches 90.6% to 91.0%, roman+nina rematch 98.9%   <- taken
```

(The 300-fight lines carry about 2 points of chance either way; ac 12 / claws -3, a lower to-hit alone, gave the
wizard-pair rematches 72.6% to 74.9% at 1000 fights.)

**After** (ac 7, claws -3: today the level `story`), roman+nina, every opening, both policies (`--opening all`;
the tool now prints the level too):

```
thieves: nib hp 5 ac 7 claws -3 1d3; gorp hp 5 ac 7 claws -3 1d3
20000 fights a line, seed 1
heroes                                     opening  policy     win  rounds  a hero down
roman+nina                                 saw      plain    99.9%    1.65         1.5%
roman+nina                                 saw      best    100.0%    1.66         0.6%
roman+nina                                 blow     plain   100.0%    1.44         1.9%
roman+nina                                 blow     best    100.0%    1.30         0.1%
roman+nina                                 rematch  plain    99.0%    2.21        11.8%
roman+nina                                 rematch  best     99.8%    2.16         3.8%
```

The weakest pairs' rematch at 20000 fights (`--heroes <pair> --opening rematch --policy plain`), and the review's
case (`--opening rematch --policy plain --fights 2000`):

```
roman+pyrrick-kettlescale                  rematch  plain    91.6%    2.74        23.9%
roman+ozzie-puddlegum                      rematch  plain    90.9%    2.74        24.5%
ozzie-puddlegum+pyrrick-kettlescale        rematch  plain    91.2%    2.72        24.1%
roman+nina                                 rematch  plain    98.9%    2.20        11.9%
```

Every pair after, every opening, plain, 1000 fights a line (`--all-pairs --opening all --policy plain --fights
1000`): the lines below 99% and the summary, as printed:

```
roman+nina                                 rematch  plain    98.6%    2.19        11.2%
roman+ozzie-puddlegum                      rematch  plain    91.0%    2.73        25.5%
roman+rue-cinderwhistle                    rematch  plain    98.8%    2.15        10.1%
roman+pyrrick-kettlescale                  rematch  plain    90.5%    2.82        25.8%
nina+ozzie-puddlegum                       rematch  plain    98.8%    2.24        13.0%
nina+pyrrick-kettlescale                   rematch  plain    98.7%    2.17        10.8%
ozzie-puddlegum+pyrrick-kettlescale        rematch  plain    91.0%    2.71        22.7%
sister-marigold-sunbeam+pyrrick-kettlescale rematch  plain    98.5%    2.31        14.5%
worst line: roman+pyrrick-kettlescale rematch plain 90.5%; median line 100.0%
```

The weakest saw and blow lines of every pair are 99.0% (roman+pyrrick, blow) and 99.4%. The weak pairs are two
wizards together (quarterstaff +1, 1d8-1, 8 HP, AC 11) in the rematch, at half health (4 HP): about 91 in 100 now.
Every line of every pair is at or above 9 in 10; there is no other floor.

## The difficulty (docs/SPEC.md section 5a, 2026-11-15 evening)

The owner: "Can we create a difficulty selector that we could adjust?", and earlier, on how a fight is made easier:
lower the roll the heroes need to hit, raise the roll the foes need. So one setting for the whole table, in the
state, and the content back to the numbers as written.

- **`game/rules/difficulty.py`:** `LEVELS` story -5, easy -2, standard 0, hard +2 (names and one line each),
  `ac(game, fig)` and `to_hit(game, fig, attack)`: the level's number is added only when the figure's side is `foe`
  at the moment of the roll (a neutral a fight turned foe gets it, the companion and the heroes never). The figure's
  own `ac` and attacks are never changed: a change of level holds from the next roll, both ways, with nothing to
  undo. `block(game)` is the snapshot's `difficulty`.
- **Where it is read:** `attack._roll` (the to-hit of the attacker and the AC of the target go into
  `dice.attack_roll`, so the result's `bonus` and `target_ac`, the roll beat's `bonus` and `against`, are the numbers
  after the level) and `view._public` (a figure's `ac`). Nothing else reads a foe's AC or to-hit for a roll:
  `tactics` picks by reach, not odds; `spells.auto_roll` (magic missile) and `heal` roll no d20 and are unchanged;
  checks and saves are a hero's own. The DM's board text prints neither hp nor ac (unchanged).
- **State:** `Game.difficulty`, default `standard` (made-up boards keep their numbers). `setup.new_game` sets
  `story`; `refresh_lobby` keeps a saved lobby's level. A save without the field: a lobby loads at `story`, a game in
  play at `standard` (decision, `store._old_level`: its figures hold the numbers it began with; a game begun after
  18:55 holds AC 7, claws -3, and `story` would make that AC 2, claws -8). SPEC 5a says "a save without the field
  loads as story"; that is true for the lobby, the only kind of old save whose figures are made anew.
- **Content:** Nib's and Gorp's own `stats` are back to the act as written (no own `ac`, so the kobold kind's 12;
  claws +2, 1d3). At `story` they roll exactly as the own AC 7, claws -3 did: a scratch count of the old numbers at
  `standard` against the new at `story`, both pairs of the guard, every opening and policy, 200 fights each, gave the
  same `Tally` (wins, rounds, downs) line for line. The other foes of the act (the Grand Pie AC 12, bite +4; the
  Wobbler AC 6, pseudopod +4) also get -5 at `story`; no test read their rolls, so none moved. The toll kobolds are
  neutral and keep theirs.
- **Tools:** `tools.odds --difficulty <level>` (default `story`, a new game's) and `--all-levels` (every level;
  the openings default to all and the policy to plain unless given). The header names the thieves as written and
  each level's numbers; every line starts with its level; with `--all-pairs` there is one summary a level. The dice
  seed does not name the level, so every level rolls the same dice and two levels differ only by the level.
- **Tests:** `tests/rules/test_difficulty.py`, `tests/state/test_difficulty_state.py`,
  `tests/table/test_difficulty_rolls.py`, `tests/tools/test_odds.py` (the count is made at story; the header; every
  level and opening; and a seeded count, roman+nina rematch plain, 300 fights, seed 2026: no level wins more than
  the level before it). The guard (90 in 100 at story) is as it was and passes with the same counts.

roman+nina, every opening, both policies, every level (`--difficulty <level> --opening all --policy both --fights
5000`, one run a level, put together; the header lines of the four runs are the same but for their level line):

```
thieves as written: nib hp 5 ac 12 claws +2 1d3; gorp hp 5 ac 12 claws +2 1d3
difficulty story (foes -5): nib ac 7 claws -3; gorp ac 7 claws -3
difficulty easy (foes -2): nib ac 10 claws +0; gorp ac 10 claws +0
difficulty standard (foes +0): nib ac 12 claws +2; gorp ac 12 claws +2
difficulty hard (foes +2): nib ac 14 claws +4; gorp ac 14 claws +4
5000 fights a line, seed 1
level    heroes                                     opening  policy     win  rounds  a hero down
story    roman+nina                                 saw      plain   100.0%    1.64         1.6%
story    roman+nina                                 saw      best    100.0%    1.67         0.7%
story    roman+nina                                 blow     plain    99.9%    1.44         1.9%
story    roman+nina                                 blow     best    100.0%    1.30         0.1%
story    roman+nina                                 rematch  plain    99.0%    2.21        11.5%
story    roman+nina                                 rematch  best     99.9%    2.15         3.8%
easy     roman+nina                                 saw      plain    98.8%    1.89         6.1%
easy     roman+nina                                 saw      best     99.9%    1.83         2.8%
easy     roman+nina                                 blow     plain    99.7%    1.65         6.5%
easy     roman+nina                                 blow     best    100.0%    1.47         0.9%
easy     roman+nina                                 rematch  plain    93.3%    2.68        29.5%
easy     roman+nina                                 rematch  best     98.3%    2.47        12.0%
standard roman+nina                                 saw      plain    96.0%    2.12        13.0%
standard roman+nina                                 saw      best     99.3%    1.99         7.1%
standard roman+nina                                 blow     plain    98.2%    1.88        14.5%
standard roman+nina                                 blow     best     99.5%    1.65         3.2%
standard roman+nina                                 rematch  plain    83.6%    2.95        43.7%
standard roman+nina                                 rematch  best     94.0%    2.78        22.4%
hard     roman+nina                                 saw      plain    89.2%    2.43        24.0%
hard     roman+nina                                 saw      best     97.0%    2.20        14.7%
hard     roman+nina                                 blow     plain    94.4%    2.15        23.6%
hard     roman+nina                                 blow     best     97.5%    1.86         8.5%
hard     roman+nina                                 rematch  plain    69.6%    3.18        59.3%
hard     roman+nina                                 rematch  best     84.2%    3.09        36.7%
```

Every pair (55 pairs), every opening, plain, 1000 fights a line, every level (`--all-pairs --difficulty <level>
--opening all --policy plain --fights 1000`, one run a level): the summaries as printed, then the worst lines.

```
story: worst line: roman+pyrrick-kettlescale rematch plain 90.5%; median line 100.0%
easy: worst line: roman+pyrrick-kettlescale rematch plain 74.8%; median line 99.9%
standard: worst line: ozzie-puddlegum+pyrrick-kettlescale rematch plain 58.1%; median line 99.5%
hard: worst line: roman+ozzie-puddlegum rematch plain 40.5%; median line 97.6%
```

```
level     the three worst lines (all rematch, plain)                                  worst saw or blow line
story     roman+pyrrick 90.5%, ozzie+pyrrick 91.0%, roman+ozzie 91.0%                 roman+pyrrick blow 99.0%
easy      roman+pyrrick 74.8%, ozzie+pyrrick 75.4%, roman+ozzie 76.1%                 ozzie+pyrrick saw 93.5%
standard  ozzie+pyrrick 58.1%, roman+ozzie 58.7%, roman+pyrrick 60.8%                 roman+ozzie saw 85.7%
hard      roman+ozzie 40.5%, roman+pyrrick 42.5%, ozzie+pyrrick 42.9%                 roman+ozzie saw 75.7%
```

`story` gives the same lines as the "after" count above (the worst, roman+pyrrick rematch 90.5%, to the tenth).
`standard` is the "before" count (96.0% saw plain at 5000 against 96.1% at 20000). Only `story` keeps every line of
every pair at 9 in 10 or more; at `easy` the two-wizard rematches are about 3 in 4, at `hard` 2 in 5. That is what the
levels are for; the guard is held at `story`, the level a new game starts at.

## The basic moves and opportunity attacks (2026-11-17)

Dash, Disengage, Dodge, Hide, Help and Shove (and a rogue's Cunning Action three) are real moves by the SRD 5.2.1,
with their marks in the Fight; foes make opportunity attacks on a hero who walks out of their reach. Where the code
is and every decision: `docs/notes/action-panel-server.md`. The odds tool's walk (`tools/odds_policy.py`) passes its
dice to `fight.step`, so a free swing rolls the counted dice.

The odds did not move: `tools.odds --all-levels` (20000 fights a line, seed 1) gives the same twelve lines before and
after, to the tenth (story 99.9 / 100.0 / 99.0, easy 98.7 / 99.6 / 92.6, standard 95.7 / 98.2 / 83.0, hard
89.0 / 94.3 / 68.8 for saw / blow / rematch, plain). The plain policy closes in on the nearest thief and never walks
away from one; the thieves come to the heroes. A closing step that would leave a foe's reach is refused, not played.
