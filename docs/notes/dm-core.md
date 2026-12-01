# DM core (Python): notes

Files: `game/dm/{brain,fake,reply,words,words_who,scene,scene_words,lint,lint_names,lint_here,lint_things,
lint_near,board_text,prompt}.py`, `game/table/passing.py`, `tests/dm/test_dm_*.py` + `tests/dm/fixtures.py` (a tiny
Thimblewick from the dataclasses), `tests/table/test_passing.py`, `tools/dm_probe.py`. 274 tests pass (204 dm, 70
pass words). Ruff clean, every file under 300 lines.

**Files added beyond my list** (each to keep one feature a file and under 300 lines): `scene.py` + `scene_words.py`
(the lint's per-board vocabulary), `words_who.py` (verb and name lists), `lint_names.py`, `lint_here.py`,
`lint_things.py`, `lint_near.py` (one rule group each; `lint.py` is the entry). No shared dataclass was changed.
**Slip:** once I ran `ruff format game/dm tests/dm` on the folders while the acts builder was writing
`tests/dm/test_acts_*.py` (same minute). If it touched them, it changed only their formatting.

## Brain: tool call or plain JSON (`uv run python -m tools.dm_probe compare 6`, re-measured after review)

glm-5.3-flash, fixture system prompt 4,476 chars + turn prompt (BOARD of Well Lane) 2,505 chars, 6 runs each.
In tool mode the prompts now ask for the tool call, not for JSON text (review finding 14):

| mode | median | min | max | valid shape | input tokens |
|---|---|---|---|---|---|
| forced tool call `reply` | 7.3 s | 6.9 s | 8.4 s | 6/6 | 2,830 |
| plain text, one JSON object | **4.5 s** | 4.1 s | 5.0 s | 6/6 | 2,018 |

Before the fix the tool mode was 16.6 s and 1/6 valid: the prompt told it to answer in JSON. **Decision stays plain
JSON**: both are valid, and JSON is about 3 s faster. reply.py checks the shape. `ToolBrain` stays in the probe.
Brain: one request (no stream), `thinking: disabled`, `max_tokens` 4000, a 45 s deadline over all attempts (each
attempt's socket timeout = time left, `clock` injectable), one retry after 1 s on HTTP 429/5xx/529, timeout,
connection error, `http.client.HTTPException` (IncompleteRead), a body that is not JSON, or an unparsable reply.
Anything else raises BrainError. It logs the seconds and the `usage` tokens, kept in `brain.last`.

## Live probe at the end (`tools.dm_probe play 2`: real prompt builder, fixture board, 6 lines x 2 rounds)

Median 4.6 s a reply (2.7-8.8 s), about 2,010 input and 75-225 output tokens. Shape: 12 of 12 valid.
- Invention ("the kobold hiding in the bush"): 2 of 2 times the brain said kindly that it was not there.
  It never invented a person or a thing and never spawned a creature.
- Lint hits: 1 of 12 replies. Nib named "Pie Highway" in his speech, then "Pie Road" after the repair. Both are
  invented place names, so the rule refused them; turn.py drops that line after the repair. The repair round now
  shows the refused reply, and the brain kept every other step word for word and changed only that word.
- Rules for acts.py/turn.py, not lint: `drop` + `catch` on the same creature (2 of 2 tricks), `fight` before
  `attack` (fine), `end_turn` on a pass (fine).
- Old-game corpus (45 lines of the saved 2026-11-13 game): fixture board 14 refused, real act and board 9 refused.
  All 9 against the real act are real inventions: sunglasses, a Pie Goblin, Scratch, Roman's hat, Nina's cloak.
  The one false alarm the review fixes caused ("snatches up a pie like a shield") is fixed and has a test.

## Review findings (17): what I did

1. fixed: the owner is any figure named before the thing in the clause. Without a match, the problem names the
   subject (the first one named). "Roman whacks Nib with his staff" passes.
2. fixed: kinds are checked for every verb: another/second/third/new/more, a number above the count here, or
   "a kobold hides/lurks/peeks". "A kobold squeals" may still be one of those here.
3. fixed: the 2-6 capitalised-word heading skip is gone. A heading now starts with Chapter/Part/Page... (at most 4
   words), and the clause after it is its title. A first word with ", a/the/his..." after it is judged as a name.
4. fixed: a capitalised run with an act-text-only or possessor-only word ("Penny" of "Penny's balloons", "Queen
   Buzzbelle"), followed by an acting verb, is refused as not on the BOARD. It may still be spoken of.
5. fixed: draws, produces, pulls/whips/takes out, puts/slips on (must own); grabs, snatches, seizes, takes, picks up
   (fine if someone here holds it or it lies here); "in a <wearable>"; up to 2 adjectives after an owner.
6. fixed: `turn_prompt(..., previous=reply)` prints "YOUR REPLY THAT WAS REFUSED" with numbered steps before the
   REFUSED lines. Brain keeps one user message (simpler than an assistant turn; the steps are in the text).
7. fixed: "at"/"by" mean standing there only after a standing verb (past one -ly adverb) or right after the
   figure's name. "beside", "next to" and "at X's side" are checked as before.
8. fixed: the absent rule looks within a comma chunk. A clause with an elsewhere marker (far below, back in, long ago,
   another zone's name...) is skipped. "In walks Maple" is now "Maple Crumbsworth is not here".
9. fixed: inversion words (up, out, in...), common sentence starters (quick, little, meanwhile...), -ly words,
   things, kinds and words the content writes in lower case ("bunting") are never a name as a first word.
10. fixed: a named owner's thing ("Roman's staff rests") is held. "the <scenery>" after a hold verb is fine ("hugs
    the crate"). REST_VERBS now has sit, rest, stand, wait and perch.
11. fixed: BOARD prints `About:` (Zone.about) and "Places of this zone" (Zone.places with about, within 24 squares;
    farther ones by name). Kit sets near the party show their `about`. `set_abouts(content)` reads
    `<content.root>/kit/sets` (cached). Zone.places names are named places for the lint and nearest_place.
12. fixed: no steps, blank fields, and a dc outside 5-30 are problems.
13. fixed: the prompt shortens itself level by level (`LEVELS`) until it is under `PROMPT_LIMIT` 9,000. It cuts at
    sentences and clauses and keeps the trait ("synergy", "dramatic reading"), and the overview keeps "sneezed".
    Real act: 8,955 chars. The fixed text is tighter, and the cast leaves out "person" as a kind.
14. fixed (see the table): the old numbers were the prompt's fault. The decision holds on time.
15. fixed: "Wait!" / bare "wait" and "Nothing!" are messages. "done/finished with my turn", "I'm finished", "end
    turn please" and "uh/um/er, I pass" pass. "Next." stays a pass: the brief lists "next".
16. fixed: 529, non-JSON bodies and IncompleteRead are retried. The double `messages` line is gone.
17. fixed: a fake clock tests that a slow first attempt shortens the second, and that a whole-deadline first
    attempt leaves none. Dottie is now a ready hero (not in play) in the fixture.

## Decisions

- parse: steps after a `check` are dropped; a missing `uses_action` is false; unknown fields are dropped.
- lint checks the speaker and names on every say; who acts here, things and distance on narrator lines only (a
  figure may boast or be wrong). A figure caught in this zone may be told bursting, but cannot speak.

## Not done

- No check for numbers, cells or "whose turn" said aloud, or that a figure said to move has a walk step.
- An invented name inside a chapter title ("Chapter Two: Scratch Strikes") passes. A first word that the content
  writes in lower case somewhere ("scratch") passes before a verb (but not with ", a ...").
- "A kobold wearing sunglasses crawls out" is caught for the sunglasses, not as a new kobold. The deadline is a
  socket timeout per attempt; a trickling read can run a little past 45 s.

## Interfaces

```python
# game/dm/brain.py
class BrainError(Exception); class Unparsable(Exception)
Brain(key=None, model=None, url=ZAI_URL, deadline=45.0, post=http_post, pause=1.0, clock=time.monotonic)
Brain.reply(system: str, user: str) -> dict   # {"steps", "uses_action"}; .last = seconds and tokens
FakeBrain(*replies).reply(system, user) -> dict   # game/dm/fake.py; pops a copy or raises; .calls = [(system, user)]
# game/dm/reply.py
Say(by, text, mood=""), Do(act, fields: dict); Step = Say | Do; ACTS; OPTIONAL; REPLY_SCHEMA; DC_RANGE
parse(raw) -> (list[Step], list[str]); uses_action(raw) -> bool
lint(say: Say, game, content, spoken_by_player=None) -> list[str]   # game/dm/lint.py
# game/dm/board_text.py
board_text(game, content) -> str; ONLY_THESE; hp_words(hp, max_hp, down); named_places(zone) -> [(name, cell)]
set_abouts(content) -> {set_id: about}
# game/dm/prompt.py
system_prompt(content) -> str   # < PROMPT_LIMIT
turn_prompt(game, content, said: (hero_id, text) | None, results=None, refused=None, instruction=None,
            previous: dict | None = None) -> str
is_pass(text) -> bool   # game/table/passing.py
```

For turn.py: lint each say against the copy after the steps before it. Prefix problems with `step n:` and pass them
as `refused=[...]` with `previous=<the raw reply>`. A RESULT line is the text after `RESULT: ` (`results=[...]`).
Call `is_pass` only in a fight, before the DM sees the message.

## The brain the host chose: providers (settings, 2026-11-15)

The host chooses the DM's brain in Settings > DM (SPEC 5b). One provider a file under `game/dm/providers/`, the
shared HTTP, retry, errors and JSON reading in `base.py` (`Asker`: deadline 45 s, first try cut at 18 s, one retry on
a transient error or an unparsable reply, as before). Each gives `reply(system, user)` -> the same reply object and
fails the same way (`BrainError`); a refusal is `Declined` (a `BrainError`), never asked again.
`game/dm/chosen.py` `ChosenBrain` is the table's brain: it reads the store at each reply (LESSONS R41) and makes a
provider again only when its id, key, model or address change. `game/dm/brain.py` keeps the old names (`Brain` is
the GLM provider with ZAI_API_KEY and DM_MODEL from the environment; `BrainError`, `Unparsable`, `read_json_text`).

| id | name | default model | key | how it asks |
|---|---|---|---|---|
| glm | GLM (Z.AI) | glm-5.3-flash (DM_MODEL) | ZAI_API_KEY | as before: Anthropic format, thinking disabled, plain JSON |
| claude | Claude (Anthropic) | claude-sonnet-5-5 (also haiku-5-5, opus-5-5, fable-5-2) | ANTHROPIC_API_KEY | Messages API, version 2026-10-21, plain JSON; thinking as low as each model takes |
| openai | OpenAI | gpt-6.1-terra (also gpt-6-luna, gpt-6.1-sol, gpt-6-astra) | OPENAI_API_KEY | Chat Completions, JSON mode, max_completion_tokens |
| gemini | Gemini | gemini-3.8-flash (also gemini-3.5-flash-lite, gemini-4-hydrogen) | GEMINI_API_KEY | generateContent, responseMimeType application/json, thinkingLevel low |
| custom | Custom | (typed) | may be empty | the OpenAI code at the typed address: plain JSON, max_tokens |

- **Plain JSON everywhere** (LESSONS R9): no provider is given the reply schema. Claude's structured outputs refuse
  the numeric and length limits of `REPLY_SCHEMA` and nothing could be tried without a key; OpenAI's and Gemini's
  JSON modes force one object without a schema; reply.py checks the shape as for GLM.
- **Claude** per model (claude-api skill, 2026-11-15): Sonnet 5.5 refuses `thinking: disabled`, so it gets
  `between_tools` (no tools here: no thinking) at effort low; Haiku 5.5 gets `disabled` at effort low; Opus 5.5 and
  Fable refuse any thinking setting, so none is sent, effort is low and max_tokens is 16000 (thinking counts toward
  it). The server-side refusal fallback (`fallbacks: "default"`, beta `server-side-fallback-2026-07-01`) is asked
  for on Sonnet 5.5, Opus 5.5 and Fable 5.2. Raw HTTP like the rest of the brain, not the SDK: one shared retry and
  no new dependency.
- **Built from the documentation, never called:** Claude and OpenAI (no key was set). OpenAI is sent no
  `reasoning_effort` (support varies by model; a refused field would break every call). Custom sends no
  `response_format` (LM Studio takes only json_schema).
- **Gemini was called for real** (docs/spend.md, under $0.01): the settings' Test question gave `{"ok": true}` in
  2.02 s (43 tokens in, 5 out), and a DM-shaped reply through ChosenBrain came back whole in 2.38 s. The thinking
  tokens (`thoughtsTokenCount`) count as output in `.last`: both are billed.
- **Ready:** a provider is ready with a key (typed in the settings, else the environment's); Custom with an http(s)
  address and a model. One that is not ready cannot be chosen; a chosen one that lost its key fails each reply with
  `BrainError` ("no ANTHROPIC_API_KEY"), and the DM answers with the toast, as with no ZAI key before.
- **DM_BRAIN=<id>** in the environment holds for that run over the file (like VOICE=off), so a playthrough can keep to
  GLM whatever the host chose; without it the file's choice holds.
- **Test** in the DM tab asks the provider "Reply with exactly this JSON object: {"ok": true}" with a 15 s deadline
  and answers the seconds, or why not (the error's words; a key is never in them).

## Fixes after review (2026-11-15)

- **Only GLM cuts its first try.** `Asker.first_try` is the whole deadline; `GlmAsker.first_try = FIRST_TRY` (18 s,
  tuned on GLM in play-3). A paid provider (Claude, OpenAI, Gemini, Custom) is not cut early: a request dropped by
  the client is still billed, so the cut cost two paid calls for one slow answer.
- **A bad address is not asked twice**: `http.client.InvalidURL` is not transient.
- **No user name or password in a Custom address**: the settings refuse an address with `@` in its host part
  (`http://me:secret@host/v1`), so a password never reaches the log, the Test's answer or the view. The key goes in
  the key field.
- **`ChosenBrain.last` names the provider** (`"provider": id`) beside the seconds and tokens, as its docstring said.

## The steal act (2026-11-18)

- `steal {who, from, item?}` (`game/dm/acts/steal.py`, after `check` in the contract order): the stagehand's steal
  rule (docs/action-panel.md section 5.2); like a check it ends the steps and the DM is asked again with the RESULT
  ("Roman sleight of hand 21 vs DC 15: success. Roman steals the gooseberry pie from Maple Crumbsworth, unnoticed:
  it is in Roman's pack now." / "... failure. Maple Crumbsworth catches Roman with a hand reaching for the gooseberry
  pie: nothing was taken."). It counts as a check of the answer. `Ctx.stole`: after it, a second steal and a Sleight
  of Hand check are refused ("The steal is rolled: tell its RESULT, with no second roll for it."): in play the DM
  answered a failed steal with a Sleight of Hand check and a give from Maple.
- **The prompt budget**: the act's line is "- steal {who, from, item?}: no check; code rolls, RESULT.". Room won
  back without a new level, by tightening other acts' words: walk (no "to: "), spawn ("new name"), move ("only if
  they said shove/push"), catch ("beat: by damage"), flee ("a creature with a flee rule."), rest ("long only where
  the zone allows."). The real system prompt is 8998 characters at level (320, 16, 55, 55) and keeps the premise:
  2 characters to spare, so the next act needs a level or more words cut.
- **The lint** (tried on a stage after a failed and a successful steal): the held rule does not know a steal's
  outcome. After a failure "Roman pockets the gooseberry pie.", "Roman grabs the gooseberry pie and walks off." and
  "Roman snatches a pie from Maple." pass (a take verb passes when anybody here has that thing: the give step is
  assumed); after a success "Roman now has the gooseberry pie." is refused (a hero's pack is not in what the held
  rule counts as had). Catching a told theft with no steal or give behind it needs a new rule (a take told only
  after a give or a successful steal in that answer): not built in this round.
