# Integration: the table, the director and the DM turn

This is the design of the part that joins the packages: `game/table/table.py`, `commands.py`, `director.py`,
`stagehand.py`, `cutscenes.py`, `triggers.py`, `setup.py`, `game/dm/acts/`, `game/dm/turn.py`, `game/__main__.py` and
`tools/playthrough/`. Read `docs/SPEC.md` and `docs/contracts.md` first. The packages it joins write their own
interfaces in `docs/notes/*.md`: use those signatures as they are.

## 1. One lock, one DM thread

- `Table` holds `game` (the state), `content`, `clients`, `floor`, `beats`, `speaker`, `brain`, one
  `threading.RLock`, a clock and an rng (both injectable).
- **Commands** (`table.command(player, kind, args)`, called by HTTP threads) take the lock, check, change, publish and
  return. They never call the brain or wait for a voice.
- **The director** is one worker thread with a job queue. A job is everything the game does by itself after a
  command: the DM's answer, creature turns, a cutscene, an arrival. A job works on **its own deep copy** of the game
  (taken under the lock), calls the brain with no lock held, and publishes in **batches**: each batch takes the lock,
  makes the copy the table's game, numbers its beats and sends them. While a job runs the floor is busy, so no
  command changes figures, the fight or the zone meanwhile. Commands that are still allowed during a job touch only
  what the job does not: `heard`, `name`, presence, and `end_turn` (which sets `end_pending`, a flag kept on the
  table, not in the copied game).
- `seq` (beats) and `v` (snapshots) are numbered at publish time under the lock, always rising.
- A ticker thread calls `table.tick()` twice a second: `floor.tick(now)`; a presence change or an opening floor
  publishes one `state` beat.
- After every publish the game is saved (`saves/current.json`). The server loads it at start: a game in play is a
  snapshot and goes on; a saved lobby or menu, or no save, is the menu (`setup.at_start`, docs/SPEC.md section 5b)
  at the saved difficulty, its `v` and `seq` going on. `new {campaign, mode}` makes a fresh lobby; `menu` goes back.

## 2. The stagehand: how anything changes the board

`Stagehand(game_copy, content, rng)` is the only writer of a working copy. Every method changes the copy through
`game/rules/` and records **events** in order; an event becomes a beat. Methods (each returns nothing or raises
`Refused(reason)`): `line(by, text, mood)`, `walk(who, goal, budget)`, `attack(by, target, attack_id)`,
`check(who, stat, dc, why)`, `drop(who, hand)`, `pick_up(who, ground_id)`, `give(item, frm, to)`,
`spawn(kind, name, near, side, holds)`, `catch(who, how)`, `flee(who)`, `join_party(who)`, `leave_party(who)`,
`start_fight(foes, opener)`, `end_turn()`, `finish_fight()`, `travel(exit_cell)`, `emote(who, emote)`,
`cutscene(on, cs)`. After each state-changing event the stagehand stores the snapshot of the copy at that moment
(`game/state/view.py`), so every beat shows the board exactly as it was then. `take()` returns and clears the events:
the director publishes them as one batch.

What the rules already decide is turned into events here, in this order: a hero's step into reach (`walk` cue), the
`roll`, `hit` or `miss`, each `drop`, a `burst` for a caught creature, `down` for a hero. A caught creature leaves
`figures` of the snapshot after its burst event.

## 3. Commands

| kind | checks, then |
|---|---|
| `name`, `claim`, `unclaim` | lobby only (`lobby.py`, `seats.py`); in a solo game only the host claims; in the menu 409 "No story is chosen yet" |
| `begin` | host; a hero taken; every seat's owner online; `new` already made the lobby game; phase `play`; job `open_game` |
| `new {campaign, mode}` | host (`choosing.py`); a campaign of `campaigns.listed` and `solo` or `multiplayer` (else 400); a fresh lobby game in that mode, from the menu, a lobby or play (the table's difficulty and host stay; `generation` +1, voices dropped, beats reset, `v` rising) |
| `menu` | host (`choosing.py`); in a lobby back to the menu game (`setup.menu_game`: no world, act, figures or seats; the difficulty stays); 409 in play; nothing in the menu |
| `difficulty {level}` | host (`game/table/level.py`); a known level (400 with the names); at any time, floor or fight or not; `Game.difficulty`, then one state beat `what: "difficulty"`, `level`. A running job takes the level into its copy at each publish (`Work.publish`), at each snapshot (`Work._view`) and just before each blow's roll (`Stagehand.level`, `stage_attack.attack`), so a level set while the DM answers holds for that answer's roll and no later beat shows the old one; `seats.carry_owners` keeps it when the job's older copy is published |
| `say {seat, text}` | owner (`seats.may_act`); `floor.refusal`; in a fight, `is_pass(text)` ends the turn with no DM call (job `after_turn`); else a `line` beat with the player's words (by the hero, no audio) and job `player_says` |
| `walk {seat, cell}` | owner; floor; outside a fight a free walk (budget 40), then `follow`; in a fight only the current hero, within `move_left`; publish; then job `after_move` only if something is due (a group noticed, a meeting cutscene, the turn is spent) |
| `attack {seat, target, attack?}` | owner; floor; the stagehand's `attack` (outside a fight it starts one with the target's group, the hero opening); publish the dice and the blow at once; job `after_attack` |
| `travel {seat, exit}` | owner; floor; a hero of the party within 2 squares of the exit; `travel`; publish; job `arrive` |
| `pick_up {seat, item}` | owner; floor; the ground item beside the hero (outside a fight a hero farther off walks up first; in a fight it must lie beside: a free object interaction, the action stays); no DM call; `after_move` only if the walk made something due |
| `end_turn {seat}` | owner; a fight; that seat's hero is current. Floor busy with this hero's own job: set `end_pending`, reply `{"ok": true, "pending": true}`. Else end the turn now and job `after_turn` |
| `heard {seq}` | `floor.heard` |

A refused command raises `Refused` with the sentence the player reads. Every seat command names its seat.

## 4. The director's jobs

Each job: `floor.busy(...)`, publish a state beat, work, publish batches, then `floor.reply_done(last_seq,
voiced_ms, online owners, now)`.

- `open_game`: the narrator reads the act's prologue and opening (line beats, voiced), then the `start` cutscene.
- `player_says(hero, text)`: `dm.turn.answer(...)` (section 5). Then `settle`.
- `after_attack(hero, result)`: the DM narrates the result in one line (`instruction`: what the dice did, in words).
  Then `settle`.
- `after_move`: a group that noticed a hero: a group that does not talk starts a fight. When a creature is up, no DM
  call is made before the dice: its turns run at once and the run's one tell has the notice first ("Nib and Gorp
  noticed Roman: the fight started where everyone stands.", plain "Nib and Gorp spot Roman. A fight!"), then the
  blows (`creatures.run(work, opened=...)`). When a hero is up (a rematch), one DM line tells the start and no blow.
  A down hero whose turn the run passes is told in that tell, after the blow that downed it ("Nina is down, knocked
  silly, and misses the turn."), not published before it. The run is told while the fight is on (the down lint
  sees it); a fight the run ended gets its aftermath in a second tell. A group that talks gets a DM beat ("let them
  speak first"). A due `meet` cutscene plays. Then `settle` (it finds a hero up, so no creature runs twice).
- `after_turn`, and the end of `settle`: while the current fighter is a creature: `rules.tactics.plan`, apply it with
  the stagehand, publish the batch at once, and collect what happened. After the run of creature turns, **one** brain
  call narrates them ("one short line each, in order; a line of the creature's own talk is allowed"); if the brain
  fails, code writes plain lines ("Gorp claws at Roman and misses."). The fight is over when no foe stands:
  `finish_fight`, then the DM tells the aftermath in two lines and ends on a choice.
- `settle` (after any job step on a hero's turn): mark the action used (section 5); if `end_pending`, or the DM sent
  `end_turn`, or the action is used and no movement is left: end the turn and run the creature turns. Then: a due
  cutscene by state (`pages`), outside a fight.
- `arrive`: the arrival cutscene of the new zone if it has not played (`{"enter": zone}`), else one DM line of what
  they find. The whole party is already there: `travel` moved every hero and every follower.
- `play_cutscene(cs)`: `cutscene on` beat (title, backdrop); the `stage` walks; the fixed `lines` (voiced); the DM
  plays the `beat` ("the cast just said these lines, word for word; do not repeat them; 2 to 4 lines; end on a choice
  for the heroes"); the `after` walks; `cutscene off`; add to `game.played`.

## 5. One DM answer (`game/dm/turn.py`, `game/dm/acts/`)

```
answer(stage, content, brain, hero_id | None, said | None, instruction | None) -> Outcome
  1. raw = brain.reply(system_prompt(content), turn_prompt(game, content, said, instruction=...))
  2. steps, problems = reply.parse(raw)
  3. try the steps on a TRIAL copy of the stage, in order:
       Say  -> lint(say, trial game, content); problems or stage.line(...)
       Do   -> acts.apply(trial stage, do, ctx); a Refused is a problem
       a `check` rolls, ends the steps, and the brain is asked again with RESULT (at most 2 checks an answer)
       a `travel` or `end_turn` ends the steps
  4. problems: ask once more with REFUSED lines (the whole reply again), and try again from the first copy.
     What still fails the second time is dropped; the drop is logged with the step and the reason.
  5. the trial that was kept becomes the stage's state; its events are the batch.
```

**Acts are a registry** (`game/dm/acts/`): one module per action, each exporting one `Act(name, fields, doc, apply)`:
`fields` are its required and optional fields with types (the reply check and the prompt's contract text are built
from them), `doc` is the one-line rule the DM reads, `apply(stage, do, ctx)` checks it against the state and changes
it through the stagehand or raises `Refused`. `game/dm/acts/__init__.py` collects them; `game/dm/reply.py` and
`game/dm/prompt.py` read the registry instead of their own lists. Adding an action is one file and one test.
Cutscene triggers are a small registry too (`game/table/triggers.py`: `start`, `enter`, `meet`, `pages`).

`ctx` carries the hero whose player spoke. Rules of the acts beyond contracts section 5:
- `walk` of a hero: only `ctx.hero`. In a fight it costs movement and is refused past `move_left`.
- `attack`: only by `ctx.hero`; outside a fight it starts one. Creatures attack only by `tactics` on their turn.
- `check`: a hero in the zone; the DC is held between 5 and 25.
- `catch`: a creature with `ways`, standing here, not a hero, not the companion; `how` is `befriend` or `trick`
  (`beat` happens by damage, in code).
- `give`: the giver holds the item, or has it in their pack, or it is in the giver's `stock` (what a person can hand
  out: Maple's pies); the taker is within 2 squares; it goes to a free hand, else to the hero's `pack`.
- `spawn`: a spawnable kind; a name no person or figure has; beside `near`; at most 2 a reply and 3 alive. It walks
  in from the nearest door, way out or edge of the zone (`game/rules/walk_in.py`; the spawn cue carries the path).
- `attack`: kept only when the player's own words declare a blow, a shot or a cast (`game/dm/declares.py`, ported
  from the old game): a shout or a question is answered as talk.
- An engine ask (no player spoke: creature turns, an aftermath, a cutscene beat) drops every act but an emote at
  once, with no repair call.
- `flee`: only a creature with a flee rule. `join_party`: not a posted figure, not a caught one.
- A guide asked for (`game/dm/hiring.py`): outside a fight, words that ask for a guide, a helper or someone to hire
  (a request: "a guide", "guide us", "anyone who could lead us", "hire"; not "the guide rope") and name nobody of the
  act (words to the Professor or Folio are theirs to answer), answered with nobody new, get the spawn step in the
  repair round (a spawnable kind the act has people of); a newcomer here who is hired and not taken on gets the
  join_party step.
- A heal named "on myself" (`game/dm/missed.py`) is the speaking hero's own: a missed heal step targets the hero.
- An act still refused after the repair cuts the reply before it; when the cut leaves no line of a player's
  answer, the brain is asked once more to leave out what cannot be done (`turn.py LEAVE_OUT`), and only then is the
  whole answer dropped.
- In a fight, on the hero's own turn, the action counts as used when the answer made an attack, a check, a catch, a
  give, a pick up or a drop for that hero, or when the reply says `uses_action`.
- The brain fails (BrainError): one toast beat "The DM lost the thread. Say that again.", nothing else changes.

Two small additions to the shared models for this: `Figure.pack: list[Held]` (carried, not shown on the model; the
party card lists it) and `Person.stock: tuple[str, ...]` (items a person can hand out).

## 6. Setup (`game/table/setup.py`)

`menu_game(difficulty, v, seq, host)`: no game chosen (phase `menu`). `at_start(saved)`: the game a server starts
with (a game in play as it is, else the menu at its level). `new_game(content, game_id, mode)`: a lobby game: world, act, the start zone, `zones_open` (every built zone that opens at
`start`), every placed person as a Figure in their own zone, no seats, `ready` heroes for the lobby snapshot.
`begin(game, content)`: one hero Figure per seat from `content.heroes[hero]` on the start zone's hero spawns; the
companion `follows: party`. The lobby snapshot adds `"ready": [{id, name, species, class, taken_by}]`.

## 7. `python -m game`

Loads the content, runs the content check (any problem: print the list, exit 1), builds the brain (GLM; with no key
the game still starts and the DM answers with the toast), the Kokoro speaker (`VOICE=off`: silent), the table (loads
`saves/current.json` if it is there) and the HTTP server, then serves. Logs one line per command and per brain call.

## 8. The two-seat playthrough (`tools/playthrough/`)

- `server.sh`: starts the game on port 8800 with `VOICE=off`, a fresh save folder under `recordings/wiring/<run>/` (or `$RUNS/<run>/`).
  It always uses GLM (`DM_BRAIN=glm`) and its own data root (`DM_ROOT=<run>/root`: content, art, music, web and
  data/kokoro are links to the repository's), so a run never spends and never writes the repository's data/.
- Two muted headless screens (`tools/eye.mjs`): host `http://localhost:8800/?mute=1&speed=6&name=Roman` and guest
  `http://guest.localhost:8800/?mute=1&speed=6&name=Nina&client=guest-1` (the page adopts `?client=` as its id).
- `play.py`: drives both seats over HTTP as those two players (the host from localhost; the guest with
  `Host: guest.localhost:8800` and `X-Client: guest-1`), listens to both event streams, waits for the floor between
  steps, takes a screenshot of both screens at every step, and checks after every step: both streams saw the same
  `v` with the same `fight.current`; no `line` beat is spoken by anyone who is not in that beat's `state.figures` (or
  the narrator, or a hero); outside a fight no snapshot has a `fight`. It writes `report.md` (each step: what was
  sent, the lines that came back, the checks, the two screenshots) next to the shots.
- Every script starts from the menu: the host makes a multiplayer game of the Runaway Bestiary (`slice.py`
  `multiplayer_game`: the title's Multiplayer and Play this story on his screen, else `new` over HTTP;
  `slice_bot.py`: `new` over HTTP), then both take heroes and the host begins.
- Scripts: `slice.py` (the opening, walk to Well Lane, the fight with attacks, "I pass my turn", End turn before
  acting, a hit that drops a pie, a catch, the well, the Underburrow cutscene) and `break_it.py` (invent a kobold in
  a bush, talk instead of attacking, befriend Gorp with a pie, walk away from the fight, one hero tries to leave
  alone, hire a spawned guide and go down the well, the camera turned behind the well with `eye eval`).

## 9. Decisions made after the readers' last report

- **Looks follow the models.** Nib's model wears round bottle-bottom goggles: his `looks` says so and the DM may say
  "goggles". Gorp's model carries a basket of pies on his back that never drops (part of the mesh); the pie in his
  right hand is a prop that does. A pie baked onto his palm in the mesh is cut out with a `hide` capsule.
- **Pages are counted per kind.** Nib and Gorp are one Kobold page. `game.pages` lists kinds.
- **A fight takes every standing hero in the zone**, wherever they stand. A hero far away walks in on their turns.
- **Dash.** On a hero's turn a walk farther than `move_left` but within `move_left + speed` is allowed when the
  action is unused: it spends the action ("You dash."). The walk command does this; it is the only automatic
  action.
- **Spells, lightly.** An attack entry may be a spell with one of three rolls: `"roll": "attack"` (a spell attack
  against AC: fire bolt), `"auto"` (always hits: magic missile, 3d4+3 force on one target, range 24), `"heal"`
  (healing word: 2d4 + the caster's modifier to a friend within 12, a hero or the companion). An entry may have
  `"uses": N` a day (0: at will); a hero's used counts live on the figure (`used: {attack id: n}`). Roman: fire
  bolt, magic missile (2 uses). Nina: vicious mockery (as an attack, as the sheet has it), healing word (2 uses).
  A spell is an action like any attack; the board shows it with the `spell` use (a bolt of light from the hand).
  The play screen lists the current hero's attacks on their turn (pick one, then click a target); the default is
  the first.
- **The pie thieves fight on sight** (they do not talk first). Talking, tricking and befriending happen inside the
  fight and use the action; a catch by befriend or trick takes that creature out of the fight like a caught one.
- **No music in the slice** and no dice to tap: the game rolls and shows the roll.
- **A covered figure** is drawn through scenery as its own model: the same texture, lit flat, mixed toward its side
  colour, never a plain picture. The well blocks its squares, so nobody stands inside it.
- **Two machines before the hub**: the same Mac with `localhost:8800` and `guest.localhost:8800` (both can use the
  mic). A second machine on the Wi-Fi (`DM_HOST=0.0.0.0`) can play by typing; its browser blocks the mic on plain
  http. The hub (https) removes that limit later.
