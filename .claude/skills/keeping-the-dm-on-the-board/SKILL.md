---
name: keeping-the-dm-on-the-board
description: Use when you change an act, the prompt, the lint, the repair round or a board cue, or the DM narrates what the board does not show.
---

# Keeping the DM on the board

The DM changes the world only through checked acts, and a line that names what the board cannot show is refused
before anyone hears it (CLAUDE.md rule 1). A rule only in the prompt does not hold (LESSONS O4): make it code.
Read first: `docs/integration.md` sections 2 and 5, `docs/notes/dm-core.md`, `docs/notes/fixes.md`.

## How one answer flows (`game/dm/turn.py`)

1. `prompt.py` builds the system part and the turn part; `board_text.py` writes the BOARD (only what is seen) and
   `board_gone.py` the "NOT HERE ANY MORE" list.
2. `brain.py` asks GLM for one plain JSON object, thinking off (R9); `json_mend.py` mends broken JSON;
   `reply.py` parses the steps.
3. Each step is tried on a trial copy: a `say` is linted (`lint.py`), a `do` runs one act of `game/dm/acts/`.
4. Problems: one repair round that shows the brain its own refused reply and the REFUSED lines (R8).
5. An act still refused cuts the reply there (`cut.py`); a line still refused is dropped and logged.
6. In an engine ask (no player spoke) every act but an emote is dropped, with no repair call.

An act with `"brief": "near"` adds PEOPLE HERE to every turn prompt (`prompt_people.py`: the whole persona, knows
and secrets of the four nearest people in sight, its own length limit, outside the system prompt's): the first
campaign has no brief, so its prompts stay byte for byte. A figure whose `voice_of` is "none" or "few" is held to it
by `lint_voice.py`. Before a change to the prompt, dump the first campaign's prompts at HEAD and after, and `cmp`
them (docs/notes/last-fixes.md says how).

The host's DM sliders (docs/notes/dm-style.md, `game/rules/style.py`) are the system prompt's DM STYLE part, after
the act's part; they win over tone, role, VOICE and house rules, and its FLOOR line never moves. A new slider is a
`Slider` in `game/rules/style_words.py` with five steps and five lines, its test in `tests/rules/test_style.py`.
After a change to a slider's words, the prompt or the model, run `tools/style_bench.py` on a save: each slider's top
must rate clearly above its bottom ("works").

The DM's patience (docs/notes/patience.md) is a PATIENCE part of the turn prompt (`prompt_patience.py`), only for
the hero whose player spoke and only when that player is not calm or the line scored above 0: with every count at
0 both campaigns' prompts stay byte for byte (`tests/dm/test_prompt_patience.py`). Code lands a mishap before the
DM answers (`game/table/mishaps.py`); the DM is told it as a fact already done, and how to tell it for its kind
(`TELLS`): a cooling in the people's faces with no injury, a jinx as bad luck with no injury, a hurt as an
accident. Never ask the DM to tell a mishap as more than the state shows (lesson 53).

## Add an act (tests first)

1. Write the test in `tests/dm/test_acts_<group>.py` the way the others are written: `real_stage()` (from
   `tests/table/real_world.py`), a `Ctx(hero="roman")` (`game/dm/acts/base.py`) and
   `acts.apply(stage, "<act>", fields, ctx)`. One call that works, and one `pytest.raises(Refused)` for each refusal.
   See it fail. `FakeBrain` (`game/dm/fake.py`) is only for a test of a whole answer, in `tests/dm/test_turn_*.py`.
2. Write `game/dm/acts/<name>.py`: `FIELDS` (`Field(name, help, kind, required, choices, low, high)`), `DOC` (the
   one line the DM reads), `apply(stage, fields, ctx)` that checks and calls the stagehand or raises `Refused` with a
   sentence the brain can act on, and `ACT = Act(name, FIELDS, DOC, apply, engine=False)`.
3. Add the module to `MODULES` in `game/dm/acts/__init__.py` (the contract order). The reply check and the prompt's
   contract text come from the registry; `tests/dm/test_acts_registry.py` checks field names agree.
4. A new kind of change goes through a stagehand method (`game/table/stagehand.py`, `stage_*.py`) that records an
   event. Add the act's row to the table in `docs/contracts.md` section 5, and the shape of a new beat or cue to
   section 3 (Beats).

## Words that depend on the act

What the DM is told about a beaten creature (the catch act's line, the WAYS head, an absolute rule, the BOARD's "not
here any more", the lint of the gone, the aftermath, a hero down) comes from one table keyed by the act's `defeat`,
`game/rules/defeat.py` (`words(mode)`, `said(status, own)`; a creature's own `gone` words through `own_words`):
never write "page", "caught" or "knocked silly" into a new line of code. What a player's words declare is
`game/dm/declares.py`: a weapon only named, lowered or sheathed, or an attack word after "not", "never", "refuse
to" in its own clause, is no blow; test a new line both ways (`tests/dm/test_declares_peace.py`). An act that changes a rule gets an act setting with today's words as its default; check that the
Dappled Downs' prompt stays the same word for word. The `quest` act is in the prompt only where the act's quests
finish (`game/rules/quests.py changeable`; `game/dm/prompt_quests.py` lists the open, done and hidden quests by id).

## A mature act (docs/notes/mature.md)

Its block (`game/dm/prompt_mature.py`) is built from `Game.heat` and holds fixed rules no act text removes; `bond`
and `interlude` are offered only where `game/content/mature.py is_mature`, as `quest` and `unlock` only where they
apply, so an act with no rating keeps its prompts byte for byte (diff both against `HEAD`). An interlude closes at the
end of its reply (`game/dm/turn.py`); only inside it does the lint let undress and bed words pass
(`game/dm/lint_undress.py`): never widen that list to other things. Any line naming a child is refused there
(`game/dm/lint_adults.py`, the child words of `game/content/check_adults.py`). A turn where an interlude can open asks the
brain for more room (`game/dm/reply_room.py`; a fake brain's `rooms` records it).

## Add a board cue

The board plays what the act did: `web/js/board/figures/cues.js` (and `cue-things.js`, `cue-leave.js` for drops,
gives, flees, bursts, spawns). Test first in `tests/js/figures-cues.test.mjs`, then add it to the `CUES` list of
`web/dev/figures.html` and look at it there (skill `checking-the-board-on-screen`).

## Add a lint rule

1. Collect real lines: the narrator lines of the runs in `recordings/` (`beats.jsonl`), the ones that should be
   refused and the ones that must pass.
2. Test first: `tests/dm/test_dm_lint_<rule>.py` (refusals and passes); `tests/dm/test_dm_lint_real.py` for lines
   against the real act.
3. Write `game/dm/lint_<rule>.py`, call it from `lint.py`. Its words come from the content (`scene_words.py`:
   `looks`, a zone's `about` and `places`, the sets, the catalogue), never a hand list of names (R8).
4. Try it on the recorded narrator lines: it must flag only real faults. There is no tool for this. Either add the
   lines as cases in `tests/dm/test_dm_lint_real.py` (its `game` fixture is Roman and Nina in Thimblewick), or write
   a throwaway script in your scratch folder: it reads the beats with `"kind": "line"` and `"by": "narrator"` from
   `recordings/**/beats.jsonl` and calls `game.dm.lint.lint(Say("narrator", text), game, content)` with the content
   of `game.content.load.load(Path("content"))` and a `game` built as that fixture builds it. Write the count of
   lines tried and flagged in your notes.
5. Narrator lines get every rule. A figure's own line gets only the speaker, name, turn and sight rules (a figure
   may boast); the here, held, near, shown and ground rules are for the narrator only (`game/dm/lint.py`).

## Check

```
uv run pytest -q tests/dm tests/table
source ~/.zshrc; uv run python -m tools.dm_probe play 2      # live GLM (flat): parse, lint, repair
source ~/.zshrc; uv run python -m tools.style_bench <save.json> --runs 2   # do the DM sliders still move it?
uv run ruff format <your files>; uv run ruff check <your files>
```

`make check` formats the whole tree: the lead runs it before a commit, not an agent while others write (R5).

Then a two-seat run (`playing-two-screens`), `break_it` included.

## Mistakes already made

O1, O2, O4, O6, O10; R8 (the repair round never showed the refused reply; whole answers dropped), R9 (prompt asked
for JSON while forcing a tool), R19 (a "finding" that the content already allowed), R20 (lines and rules from the
last zone), R21 (a new system dropped an old rule's test), R22 (a heal with no picture: every change to a figure
is a cue in `web/js/board/figures/cues.json`), R27 (two figures changed in one go, then two cues with the same
state: a cue's state shows only what that cue changed), R29 (an ask about turn order must also say never to name
whose turn it is, and must be sent on every way the thing can start), R37 (the DM was asked to tell a notice before
the foes' dice and told a hit and a hero down; the roll missed: never ask the DM to tell what no dice have made, and
read each DM line of a run against the roll that follows it), 53 (a cooling mishap told as a wax burn: a mishap's
telling says only what its kind changed).
