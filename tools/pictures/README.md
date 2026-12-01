# The picture tool

A world's pictures from its picture sheet, `content/worlds/<world>/pictures.json`: the act's cover, its cutscene and
interlude cards, and the zones' painted grounds. Part of the campaign engine (`CLAUDE.md`, docs/SPEC.md section 12);
the figure tool (`tools/figures/`) is its model and lends it the Gemini call, the money rules, the spend file and the
roots.

```
uv run python -m tools.pictures plan  <world> [card...]     free: each card painted or not, where, what the rest costs
uv run python -m tools.pictures paint <world> [card...] --yes "<owner's words>" --cap '$0.30' [--again] [--job <name>]
uv run python -m tools.pictures sheet <world> [card...]     free: recordings/pictures/<world>/sheet.html
```

`--content`, `--art`, `--spend`, `--recordings` (before the command) move the roots; tests use them through `Deps`.

## The sheet

```json
{"act": "the-invitation", "style": "...",
 "cards": {"cover": {"kind": "cover", "aspect": "16:9", "text": "..."},
           "pass-closes": {"kind": "cutscene", "aspect": "16:9", "text": "..."},
           "ground-karnholt": {"kind": "ground", "aspect": "4:3", "style": "<its own style>", "text": "..."}}}
```

A card is painted from its own `style` (or the sheet's), a space and its `text`, by one Gemini call
(`gemini-nano-banana-2.1`, 2K, the card's aspect: `tools/figures/gemini.py`). Where it goes:

| kind | file |
|---|---|
| `cover`, `cutscene`, `interlude` | `art/cutscenes/<act>/<card>.jpg` (the act names it in `cover` or a cutscene's `backdrop`) |
| `ground` (id `ground-<zone>`) | `art/kit/grounds/<zone>.jpg` and `content/kit/index.json` `grounds.<zone>`: file, real px, sha256, bytes, usd, made |

A card whose file is there is painted (the lead's seven of The Invitation were painted by hand and show so); a ground
counts as painted when the kit index's file for its zone is there. A painted ground the index lacks gets its entry
from `paint` for free.

## Money

As the figure tool's, in code: `paint` refuses without `--yes` and a `--cap` in dollars and says what the run costs
first; a row goes into the spend file (`docs/spend.md`, a table headed `### tools.pictures: <job>`) before each call
and its real (about $0.06, the API's token counts) after; it stops before a call over the cap. One try a card: a
failed card (kept in `art/kit/raw/<world>/pictures.state.json`) and a painted one are painted again only with
`--again` and words other than those of the try before. `--again` sets an old scene card aside as `<card>.old<n>.jpg`;
a ground painted again gets a new name, `<zone>-r<n>.jpg`, and the index follows it (a remote screen keeps an old
painting under its old name: LESSONS R13, R48).

## Code

One job a file: `cli.py`, `sheet_file.py` (the sheet), `places.py` (where things go), `paint.py`, `ground_index.py`,
`image_size.py` (a JPEG's or PNG's size from its head), `plan.py`, `page.py`. Tests: `tests/tools/pictures/` (a fake
Gemini; nothing touches the network, `art/`, `recordings/` or `docs/`).
