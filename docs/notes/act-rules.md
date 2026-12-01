# The act's rules (package C, 2026-11-19)

Some rules of the first campaign were in code and fit only its story: a beaten creature is caught and bursts into
pages, progress is counted in pages, quests never finish, a beaten party gets a rematch. Each is now an act setting
in data, with today's rule as the default. The Dappled Downs names none of them and plays as before: its system
prompt and turn prompt are byte-identical to the ones before this work (checked by a diff of both prompts, made by
the code at HEAD and by this code, for the real act with a caught kobold on the board).

## The data shapes (for the content writer)

All in the act file, `content/worlds/<world>/acts/<act>.json`; every key is optional.

```json
{
  "defeat": "slay",
  "refuge": {"zone": "karnholt", "place": "The church", "line": "You wake on the cold flags of the church at dawn."},
  "quests": [
    {"id": "who-rose", "name": "Who rose?", "summary": "...", "giver": "marta", "hidden": false,
     "done": {"gone": ["risen-1", "risen-2", "risen-3"]}},
    {"id": "hunters-tools", "name": "The hunter's tools", "summary": "...", "giver": "abram",
     "done": {"holds": ["ash-stake", "holy-water", "silver-mirror"]}},
    {"id": "varga-crypt", "name": "The Varga crypt", "summary": "...", "giver": "abram", "done": {"enter": "crypt"}},
    {"id": "the-invitation", "name": "The Invitation", "summary": "...", "giver": null,
     "done": {"quests": ["varga-crypt", "the-pale-daughter"]}},
    {"id": "the-bargain", "name": "The bargain", "summary": "...", "giver": null, "hidden": true,
     "done": {"told": true}}
  ],
  "zones": [{"zone": "churchyard", "opens": {"quest": "the-pale-daughter"}}],
  "levels": [{"level": 2, "quest": "first-laid-to-rest"}, {"level": 3, "quest": "varga-crypt"}],
  "cutscenes": [{"id": "lord-at-the-door", "when": {"quest": "hunters-tools", "meet": "lord"}, "...": "..."}]
}
```

- `defeat`: `"catch"` (default) or `"slay"`. With slay a creature at 0 HP is **slain** (it drops what it holds,
  falls, lies about a second, fades out, is gone; no page, `Game.pages` untouched); the DM's `catch` with `how`
  `befriend` (lay it to rest) or `trick` leaves it **rested** (it drops what it holds, a pale light rises through
  it, it fades, is gone). A slay act's house rules must not say "page" (the check). Creature `ways` keep their keys
  `beat`, `befriend`, `trick`: in a slay act `befriend` is "lay it to rest (by its name and what it left undone)".
- A quest's `done`, exactly one of:
  - `{"gone": [...]}`: each figure id is caught, slain or rested. A kind id (a kind the act places or a spawnable
    one) counts one gone figure of that kind each time it is named: `{"gone": ["risen-dead"]}` is "the first of the
    risen", `["risen-dead", "risen-dead", "risen-dead"]` three of them, placed or spawned.
  - `{"enter": "<built zone of the act>"}`: the party has been there.
  - `{"holds": ["<item>", ...]}`: the heroes hold, wear or carry all of them between them (a name twice: two).
  - `{"quests": ["<quest id>", ...]}`: those quests are done.
  - `{"told": true}`: the DM finishes it with the `quest` act.
  The game marks an **open** quest done the moment its rule holds, outside a fight, when a job settles (at the
  moment zones opened by pages before). A hidden quest waits until the DM opens it. A quest with no `done` stays
  open for ever. The `quest` act is offered only in an act where some quest has `done`.
- `{"quest": "<id>"}` (that quest is done) in three places: a level milestone (`{"level": 2, "quest": "q"}`), a
  zone's `opens` (`{"quest": "q"}`; `{"pages": N}` and `{"enter": "<zone>"}` also open a zone), a cutscene's `when`.
  A `when` with only `quest` may play anywhere, so its speakers must be the narrator or a follower (the check);
  pair it with `meet` to play it where a person stands: `{"quest": "hunters-tools", "meet": "lord"}`.
- `refuge`: `{"zone", "place", "line"}`. The zone is built and opens at the start; the place is a named place of it
  (an area of `places`, an object, a door, a building or a set, any case) with four free squares within four squares
  once the act's people stand where it places them; the line is one sentence for the DM. When a fight ends with
  every hero down: each hero rises at 1 HP where it lies (its `rise` cue), then the party (heroes and followers) is
  put on the free squares nearest the place in one `travel` cue (`refuge: true`), `Game.defeats` + 1, no rematch is
  recorded, and the DM's aftermath is told: "Every hero went down: the party was beaten. They wake at <place> in
  <zone>, each hero with 1 hit point. <line> It is the first time the party was beaten." (then "The party has been
  beaten 2 times now."). The foes run off with what they hold only when the refuge is in the fight's own zone.

**The `quest` act as the DM is told it** (in the contract, only where the act's quests finish):

```
- quest {id, state}: open a HIDDEN quest the heroes just learned of; done only for an open quest you finish (say so).
```

and the quests part of its turn prompt:

```
OPEN QUESTS:
- hunters-tools: The hunter's tools: ...
- the-locked-church: The locked church: ... (done when you say so: quest, state done)
DONE QUESTS: Who rose?.
HIDDEN QUESTS (open one with quest, state open, once the heroes learn of it):
- the-bargain: The bargain: ...
```

Refusals: an unknown id ("There is no quest 'x': use one of ..."), opening a quest already open or done, opening one
that is not hidden, finishing one not open ("open it first"), finishing one whose rule is not told ("... is not yours
to finish: the game marks it done itself when its goal is reached."), an act whose quests never finish ("This
story's quests are not changed by an act: leave quest out."), an engine ask.

## Where it lives

| What | File |
| --- | --- |
| the modes, the statuses gone for good, the cues, every word for the DM | `game/rules/defeat.py` (new) |
| caught, slain or rested at the end | `game/rules/catch.py`; the DM's catch `game/table/stage_defeat.py` (new) |
| quests that finish, the act's rule, progress by pages, a zone or a quest | `game/rules/quests.py` (new); `game/table/stage_quests.py` (new: the `quest_open`, `quest_done` beats) |
| when quests finish and zones open | `game/table/jobs.py` settle (`_open_zones`, was `_open_by_pages`) |
| the quest trigger | `game/table/triggers.py` |
| milestones by quest | `game/rules/levels.py` (`reached` is `quests.progress`) |
| the refuge | `game/table/refuge.py` (new), `game/table/creatures.py` close_fight, `game/rules/fight.py` finish (`refuge`), `game/table/stagehand.py` finish_fight (`refuge`) |
| `Game.defeats`, the statuses | `game/state/model.py`; the snapshot's `quests`: `game/state/view.py` |
| the DM's quest act | `game/dm/acts/quest.py` (new), `game/dm/acts/__init__.py` (`contract_text(docs, skip)`) |
| the DM's words | `game/dm/prompt.py` (`contract`, the ways head, the absolute rule, the turn's end), `game/dm/prompt_quests.py` (new), `game/dm/board_gone.py`, `game/dm/lint_living.py`, `game/dm/lint_shown.py`, `game/dm/scene.py` (`gone_as`, `defeat`), `game/dm/acts/catch.py`, `game/table/telling.py`, `game/rules/spell_words.py` (`game/rules/casting.py` passes the mode) |
| the content | `game/content/model.py` (`Act.defeat`, `Act.refuge`), `game/content/load.py` |
| the checks | `game/content/check_defeat.py`, `check_quests.py`, `check_progress.py`, `check_refuge.py` (new), `check_levels.py`, hooked into `check.py` |
| the page | `web/js/board/figures/cue-end.js` (new: `slain`, `rested`), `rest-looks.js` (new: the pale light), `cue-leave.js` (`dropsOf` exported), `cue-rules.js`, `cues.js`, `cues.json`; `web/js/ui/framing.js` (the camera frames both cues as it frames a burst) |

## Decisions

- **The cue is `rested`, not `rest`.** `rest` is already a quiet state beat (the party's short or long rest) and the
  tests forbid a name in both lists. `rested` matches the status, as `slain` does.
- **The quest act only where quests finish.** It is in the registry for every act, but the contract and the turn
  prompt show it, and it is accepted, only in an act where some quest has a `done` rule. So the Dappled Downs' prompt
  is unchanged word for word, and its hidden quests are not suddenly opened by the DM.
- **Only open quests finish by their rule**; a hidden one whose rule holds waits until the DM opens it, then is done
  at the next settle.
- **A kind in `gone` counts**, and a name twice in `holds` needs two: so "the first of the risen" and "three of them"
  are data.
- **A hero down has the mode's words too**: "knocked silly" (catch), "down and bleeding" (slay), in the creature run,
  the narrator's missed-turn line, the blow and spell facts and the aftermath of a beaten party without a refuge
  (the design: "Nobody is knocked silly here").
- **A refuge carries the party; its foes stay**, except when the refuge is in the fight's own zone (then they run
  off as today, or the next step would start the same fight again). The rise cues come first (each hero gets up
  where it fell), then one travel cue. No arrival cutscene of the refuge's zone fires on this move.
- **A slain creature lies once its fall clip is over** (`fallMs`: the model's fall clip, else the tip), then about a
  second (`LIE_MS`), then fades. The kobold models' fall clips are about three seconds long.
- **A burst told in a slay act** is refused with "Nothing bursts into pages in this story: ... leave the pages out."
- **The snapshot carries `quests`** (`{id, name, state}`, open and done, never an unopened hidden one), so a screen
  can show a done quest; no page shows quests yet.
- Two files outside the list were touched, one change each: `game/rules/fight.py` (`finish(..., refuge)`: heroes at
  1 HP, no rematch record) and `game/rules/casting.py` (passes the act's mode to the spell's words); and
  `web/js/ui/framing.js` (the two new cues frame their figure, as a burst does).

## Checks (2026-11-19)

- Tests first for each point, in both modes where there is a mode: `tests/rules/test_defeat.py`,
  `tests/rules/test_quests.py`, `tests/table/test_defeat_stage.py`, `tests/table/test_quest_progress.py`,
  `tests/table/test_refuge.py`, `tests/dm/test_defeat_words.py`, `tests/dm/test_acts_quest.py`,
  `tests/content/test_check_act_rules.py`, `tests/content/test_load_act_rules.py` (an act file in `tmp_path`),
  `tests/js/figures-cue-end.test.mjs`; the slay act of the tests is the real Dappled Downs with act fields replaced
  (`tests/table/act_rules.py`).
- `nice -n 19 uv run pytest -q --ignore=tests/tools/figures`: 2473 passed. `node --test "tests/js/*.test.mjs"`: 1536
  passed. Ruff format and check, eslint and prettier on every file changed: clean.
- `uv run python -m game.content check`: "The content is sound."
- The look: `web/dev/figures.html` (its panel has no buttons for the new cues; they were played through
  `figs.board.cue`, the board's own cue player, on the remote headless screen, port 9403):
  `recordings/act-rules/slain-0-before.png` to `slain-4-gone.png` (Nib drops both pies, plays his fall, lies on his
  back, fades, the pies stay), `recordings/act-rules/rested-0-before.png` to `rested-4-gone.png` (Gorp drops his pie,
  a pale light rises from his feet through his chest and away over his head, he fades, the pie stays). No board error,
  no console error.

## Still to know

- The DM's ROLE (`game/dm/prompt.py`) says "a gentle, funny game for friends: a warm storybook narrator" for every act.
  A dark act needs its own; it should be an act setting too (not in this package).
- No lint rule refuses a death told of a creature still standing in a slay act ("Pell falls dead" before the blow);
  the capture rule knows only pages.
- No page shows quests yet; the snapshot and the `quest_done` beat carry them.
- The pale glow of `rested` is drawn over everything (no depth test), so it shows through a figure in front.
- A party carried to a refuge in another zone gets no arrival line beyond the aftermath, and that zone's `enter`
  cutscene does not fire on the move.
- Not played on two seats: no slay act exists yet (the content writer comes next). Proven on test acts over the real
  zones and on the dev page.
