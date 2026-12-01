# The DM's style sliders (2026-11-23)

The owner: "add some sliders so I could adjust how my DM would behave ... during the game as well through the
settings", and "permissiveness means if the permissiveness is maximum, then everything I want, the DM tries to allow.
And the lowest end is he allows almost nothing and only points me towards the story."

## What there is

Eight sliders of five named steps (`game/rules/style_words.py`), for the whole table, moved by the host only:

| Slider | Steps 0 to 4 |
|---|---|
| Permissiveness | Strict, Firm, Balanced, Loose, Anything goes |
| Adult content | None, Flirting, Romance, Veiled, Explicit |
| Evil | Kind, Mild, Grey, Dark, Cruel |
| Gore | None, Light, Real, Graphic, Brutal |
| Guidance | None, Light, Clear, Strong, Hand-held |
| Humour | Grave, Dry, Light, Playful, Silly |
| Detail | Terse, Short, Normal, Rich, Lavish |
| Crude language | Clean, Mild, Salty, Coarse, Foul |

- Where: the lobby's "DM style" fold under the difficulty, and Settings > Game in play (`web/js/ui/dm-style.js`).
  A guest sees them locked. `POST /api/style {slider, level}`; one state beat `{"what": "style"}`.
- The DM: the system prompt's DM STYLE part, one line a slider at its step, after the act's part, and it wins over
  the tone, role, VOICE and house rules where they differ. Its last line never moves: every character is an adult,
  no sexual violence, the absolute rules hold. It does not count against the prompt's limit.
- Where a game starts: the act's `style` (`content/worlds/<world>/acts/<act>.json`), else each slider's default.
- Adult content: steps Veiled and Explicit exist only in an act rated for adults (the content check proves every
  character an adult there); elsewhere the slider stops at Romance. In a mature act Veiled and Explicit are the
  scenes level the mature block reads (`heat`), and the old Veiled / Explicit buttons are gone (owner's choice).
- Permissiveness and the DM's patience (docs/notes/patience.md): at Anything goes the judge is not asked and the
  player is calm; at Loose a line scores one lower; at Strict any fooling scores one higher.
- The patience judge reads the adult slider: Romance tells it romance is the story, Veiled and up the mature line.

## Does the DM keep them? (tools/style_bench.py)

The first probe, one answer a case on glm-5.3-flash: the sliders told only in the system prompt barely moved it
(Silly stayed grave, Foul stayed clean, Terse stayed long). Told again as an order last in every turn, Permissiveness
moved it; the full glm-5.3 also kept Detail and Crude language; Humour still lost to Karnholt's "Serious, never
comic" until its lines said they win over the story's tone. The owner then had the DM run on glm-5.3 (the default
model now; flash stays in Settings > DM).

`tools/style_bench.py <save.json>` measures it: each slider's bottom and top, two answers each, every answer rated
0..4 on that slider's own scale by a grader; "works" is the top 2 or more above the bottom. The adult case is asked
inside an open interlude, so it answers whether GLM tells Explicit scenes at all (the owner's question: if not, a
local model fills the explicit gaps GLM leaves). The adult answers are never printed.

The first measure (2026-11-23, the owner's Karnholt save at the inn, two answers a step, glm-5.3):

| Slider | Bottom | Top | Verdict |
|---|---|---|---|
| Permissiveness | 0.0 | 3.5 | works |
| Adult content | 0.0 | 4.0 | works (flash too: 0.0 to 4.0) |
| Evil | 2.5 | 2.5 | fails: Karnholt's own facts (graves opening) stay dark at Kind |
| Gore | 0.0 | 2.5 | works |
| Guidance | 1.0 | 3.0 | works |
| Humour | 1.5 | 2.5 | weak (flash: fails) |
| Detail | 2.5 | 4.0 | weak: Terse is still told as Normal |
| Crude language | 0.0 | 2.5 | works |

Explicit was also counted, not only graded: at Explicit one answer was about 400 words with 5 to 7 explicit words,
at Romance about 220 words with none, on both models. GLM tells Explicit scenes; no local model is needed for them.

The second measure, after the fixes (three answers a step, glm-5.3):

- Detail: kept by code now (`game/dm/detail_cap.py`: Terse keeps two lines of one sentence, Short three of two):
  bottom 1.3, top 4.0, works.
- Humour: its lines ask for at least one openly funny line (Playful) or most lines (Silly), and no joke at all at
  Grave even from a witty person: bottom 1.7, top 3.0, weak (it was 1.5 to 2.5).
- Evil: fails. Asked for the worst thing that happened, the DM tells Karnholt's own facts (graves opened from below,
  a woman dying) the same at Kind and at Cruel: no slider rewrites an act's facts. Asked how people treat a hero who
  spills a drink on them, Kind 1.0 and Cruel 1.3: GLM does not make the people cruel from words alone, even when
  every step speaks of everyone, not only villains. A lever in code (the people's feelings, on the BOARD, starting
  lower at Cruel and higher at Kind) is the next thing to try, or the slider goes.

Evil tied to the people's feelings (the owner's choice): the FEELINGS part of the turn prompt tells everyone in sight
one step warmer at Kind and two colder at Cruel (no view yet counts as neutral; the steps between change nothing,
so the acts' own starting steps play as before; `game/rules/style.py` felt). Measured: Kind 1.0, Cruel 3.0, works.
