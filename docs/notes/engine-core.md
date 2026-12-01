# Engine core (Python): notes

Part 1 of the integration (docs/integration.md sections 2 and 5): the stagehand, the acts registry, the DM answer.

Files: `game/table/{stagehand,stage_attack,stage_things,stage_moves,refusal,cast}.py`, `game/dm/acts/` (base.py,
`__init__.py` with the registry, one module per act), `game/dm/turn.py`, `game/rules/spells.py`. Changed:
`game/state/{model,store,view}.py`, `game/rules/{attack,fight}.py`, `game/dm/{reply,prompt}.py`,
`content/heroes/{roman,nina}.json`. Tests: `tests/table/test_stagehand{,_attack,_things}.py`,
`tests/dm/test_acts_{registry,moves,things,fight}.py`, `tests/dm/test_turn{,_flow,_spells}.py`,
`tests/rules/test_{spells,dash}.py`, `tests/state/test_pack_and_uses.py`; helper `tests/table/real_world.py` (the
real content as a game in Well Lane). 120 new tests, most on the real content.

**Files not in my list:** `stage_attack.py`, `stage_things.py`, `stage_moves.py` (the stagehand split to stay under
300 lines), `refusal.py` (Refused without an import cycle), `cast.py` (Figure from a Person, a hero sheet or a
kind: spawn needs it, and setup.py can use it), `game/rules/spells.py` (uses, auto, heal: attack.py would pass 250
lines and heal shares nothing with a blow).

## Interfaces

```python
# game/table/refusal.py   (game.table.stagehand re-exports Refused)
class Refused(errors.Refused): __init__(reason, status=409)       # a commands' Refused too: .status, .reason
# game/table/stagehand.py
Stagehand(game, content, rng=None, view=None)    # view(game) -> snapshot; default: view.snapshot with the DM's floor
  .game .content .rng .events; fork() -> Stagehand (deep copy, events so far); adopt(trial); take() -> [events]
  line(by, text, mood="")            # narrator or a figure here (a hero's own words too); appends Game.log (last 100)
  walk(who, goal, budget=None)       # goal: cell, cell name, figure id. In a fight: fight.step(dash=hero); else walk
                                     #   + follow (walk cues for the followers)
  attack(by, target, attack_id=None) -> resolve result   # outside a fight: start_fight(target's group, opener=by)
  check(who, stat, dc, why="") -> "Nina persuasion 15 vs DC 12: success."
  drop(who, hand_or_item); pick_up(who, ground_id); give(item, frm, to)   # frm may be "ground" (item = ground id)
  spawn(kind, name, near, side, holds=None) -> new figure id (the name in lower case, made unique)
  catch(who, how); flee(who); join_party(who); leave_party(who); emote(who, emote); toast(text)
  start_fight(foes, opener=None); end_turn(); finish_fight(); travel(exit_cell); cutscene(on, cs: Cutscene)
EMOTES  # the board's emotes (web/js/board/figures/emote-moves.js)
# game/table/cast.py
figure_of_person(person) / figure_of_hero(sheet, seat, zone, cell) / figure_of_kind(content, kind, fid, name,
  zone, cell, side) -> Figure;  attacks_of(entries) (drops keys Attack does not have, e.g. a damage "type")
# game/dm/acts/__init__.py
ACTS: {name: Act}; apply(stage, name, fields, ctx); required(name); optional(name); field_kinds(); field_help();
choices(); contract_text()
# game/dm/acts/base.py
Field(name, help, kind="text"|"int"|"list"|"choice", required=True, choices=()); Act(name, fields, doc, apply)
Ctx(hero, spawned, checks, used, result, end_turn, travelled, stop); MAX_SPAWNS = 2; MAX_CHECKS = 2
# game/dm/turn.py
answer(stage, content, brain, hero_id=None, said=None, instruction=None, clock=time.monotonic) -> Outcome
Outcome(events, used_action, end_turn, travelled, calls, seconds, dropped, failed); LOST (the toast text)
# game/rules/spells.py
uses_left(fig, attack); spent_refusal; spend; turn_refusal(game, me); auto_roll(attack, target, rng); heal(...)
# game/rules/fight.py
step(game, content, figure_id, goal, dash=False); dash_budget(game, figure_id) -> int
```

## Events (what the director publishes as beats; it adds seq, v, audio, ms)

- `line {by, name, text, mood}` (no state; narrator's name is "Narrator"). `toast {text}`.
- `roll {who, what, label, dice, bonus, total, against, ok, crit, damage}` + `attack`, `target` for a blow; `what`
  is attack | damage (a spell that always hits: the dice are the damage dice, `against` "") | heal (+ `heal`: hp
  restored) | check | save (`against` "DC 12").
- Cues, each with `state`: `walk {who, path}` (+ `dash: true`), `hit {who, by, use, damage}`, `miss {who, by,
  use}`, `drop {who, item: ground id}`, `pick_up {who, item}`, `give {who, to, item}`, `burst {who, how}`,
  `spawn {who}`, `flee {who, path, exit: [x, y]}`, `travel {who: [ids], exit, to}`, `turn {who}`. Without state:
  `attack {who, target, use}` (between the roll and the hit), `emote {who, emote}`.
- `state {what, who?}` with state, for changes the board has no cue for (it throws on an unknown cue):
  `down`, `heal` (+ `by`, `amount`), `join_party`, `leave_party`, `fight_over`.
- `cutscene {on, id, title, backdrop: "/art/..."}` with state (`game.cutscene` set / cleared; `played` on off).
- The order of a blow: [turn when it opens the fight], walk (closing in), roll, attack, hit|miss, drop..., burst,
  down. A refused blow changes nothing, the fight it opened included (deep copy kept for the call).

## Decisions

- **The burst's state is the first without the creature** (integration.md and the brief say the burst state still
  lists it). The code is the fact: the board's `burst` cue removes the figure and then `sync(beat.state)`, which would
  put it back; the rules call `on_event("caught")` after the status change. The hit and drop states still list it.
- `attack` cue added (the board plays the attacker's move with it; integration's order has none).
- No "down" or "heal" cue: the board throws on cues it does not know; they are `state` events with `what`.
- Dash is opt-in (`fight.step(..., dash=True)`) so the rules' own tests (a step past move_left is refused) stay as
  they are; the stagehand passes `dash` for heroes. A creature never dashes.
- `Attack.bonus` is stored and shown only: every spell is the action in the slice (SPEC: "a spell is an action").
- Heal: the caster, a hero or a friend in range and sight, hurt; refused "Roman is not hurt."; restores up to
  max_hp, clears `down`. Outside a fight a heal starts no fight. Uses are refused before a fight opens.
- Spent spell (and any refused act) is a REFUSED line: "Roman has no magic missile left."
- Give: the giver's hand, pack or `Person.stock` (unlimited); a taker within 2; a non-hero with full hands refuses.
  A gift from stock plays as a give cue though the giver's hand held nothing (the board may need to allow that).
- Spawn: a newcomer stands on the free square nearest `near` (no walk-in path yet: the board grows it in). A foe
  spawned in a fight joins it. Newcomers alive: non-heroes not in `act.people`, at most 3.
- The acts' rules beyond the stagehand's: a hero acts (walk, drop, pick up, give from, emote) only for `ctx.hero`;
  attack only by `ctx.hero` (creatures by tactics); travel needs a hero within 2 squares of the exit (the DM can walk
  there first); catch refuses `beat` ("attack instead"), the companion, heroes, people without ways (a newcomer of a
  catalogue kind can be caught); check clamps the DC to 5..25 (reply.py refuses outside 5..30 before that).
- `fight` act: no opener (the order decides); the groups of the named foes go into `game.noticed`.
- turn: one repair round **per brain reply** (the first reply and each check-hop reply), so at most 6 calls; at
  most 2 checks an answer (a third is refused: "No more checks in this answer"). Spawns are counted per reply.
  Each reply is tried on a fresh fork of the kept part, so a repaired reply runs from the same copy; the dice of a
  refused trial are spent (randomness, not a state change). A brain failure at any point drops the whole answer
  (the check hop's first part too): only the toast. A `say` whose `by` is the name of a figure here is taken as
  its id before the lint.
- `used_action`: in a fight on the speaking hero's turn: an act used it (ctx.used), or the reply said
  `uses_action`, or the rules spent it (an attack, a dash). The turn does not set `action_used` for a talk: the
  director's settle does, from the Outcome.
- prompt.py: CONTRACT = head + `acts.contract_text()` + examples. The act docs are written short and the check
  example was dropped so the real system prompt stays under PROMPT_LIMIT at the level that keeps the overview's
  premise (8,941 chars of 9,000: the next act added will shrink the personas a level; see LEVELS).
- Nib's goggles: the content fix pass already wrote them into his `looks` ("round green-glass goggles made from two
  bottle bottoms over his eyes"), so I did not change figures.json.

## After the review (findings 1, 2, 4, 5, 8, 10, 11, 14; tests in tests/dm/test_{acts_rules,turn_unkept}.py)

- **Engine asks change nothing**: `acts.apply` refuses every act in an answer with no hero (`ctx.hero` None)
  unless the act is marked `Act(..., engine=True)` (only emote). So a tell can no longer travel the party, catch,
  give or walk; the travel act, catch and the rest need a player's word by this one rule.
- **An act that still fails after the repair drops the whole answer** (`turn.Unkept`, a BrainError): the reply's
  lines told it as done ("Roman catches the pie"). A player's answer shows the LOST toast; a tell falls back to the
  plain lines. A line that still fails is dropped alone, as before. A do item that did not parse counts as an act.
- **Turns**: the DM's `walk` of a hero never dashes (`Stagehand.walk(..., dash=False)`; the walk command passes
  `dash=True`, the only automatic action). `flee` is refused out of the creature's own turn. `give` from the ground
  is a pick up: the taker must be the speaking hero.
- **Names**: `base.named(wanted, names)`: the name spelled out, else every name holding all its words (never part
  of a word); several fit: refused with the choices. Used by `goal_of` (walk) and `travel.exit_cells`.
- **Code bugs raise**: `turn._guarded` catches Refused only (an act fuzz with odd DM values raised nothing else).
- **One answer, one time limit**: `turn.ANSWER_LIMIT` (90 s): no new brain call after it; the answer fails.
- **Registry**: `acts.merge_fields` raises when two acts give one field name a different kind, choices or range
  (`Field.spec()`); `Field.low/high` set an int's range, read by reply.py's check and schema (min/max). The DC is
  5..25 in both now (it was 5..30 in reply.py). reply.py lost WAYS / SPAWN_SIDES (unused). PRINCIPLES says
  creatures act by code, never by the DM's steps (8,928 chars of 9,000). A new state change still needs a
  Stagehand method: by design, the stagehand is the one writer (integration section 2).

## Not done

- The table, commands, director, setup, triggers, `python -m game` and the playthrough (later parts). Nothing was
  looked at on screen: the events have only been checked against the board's cue rules by reading them.
- The spawn walk-in path from the nearest edge or door. Large creatures, opportunity attacks, conditions.
- Lint (DM core, report only, review finding 9): held / here / near / ground checks run on narrator lines only, so
  a figure's own say ("Look at the sword in my hand!") can name a thing nobody holds. Acceptance 2 names narrator
  lines; SPEC section 6 asks it of every say. Left to the DM core.
