# The figure tool

A world's figures from its casting sheet, `content/worlds/<world>/casting.json`: a painting, Tripo's model, rig and
clips, the shrunk file and the catalogue entry. Part of the campaign engine (`CLAUDE.md`). The skill
`.claude/skills/adding-a-figure/SKILL.md` says when to use it.

```
uv run python -m tools.figures plan   <world> [id...]      free: each figure's steps, what the rest costs
uv run python -m tools.figures paint  <world> <id...> --yes "<owner's words>" --cap '$0.20' [--again] [--job <name>]
uv run python -m tools.figures sheet  <world>               free: recordings/figures/<world>/sheet.html
uv run python -m tools.figures model  <world> <id...> --yes "<owner's words>" --cap 95 [--again] [--job <name>]
uv run python -m tools.figures shrink <world> <id...>      free: art/models/<world>/<id>.rigged.glb
uv run python -m tools.figures adopt  <world> <id...>      free: "<world>/<id>" in content/catalog/figures.json
uv run python -m tools.figures prop   <world> <id...> --yes "<owner's words>" --cap 60 [--again] [--job <name>]
uv run python -m tools.figures face   <world> <id...>      free: art/faces/<world>/<id>.jpg for the turn strip
```

`--content`, `--art`, `--spend`, `--recordings` (before the command) move the roots; tests use them through `Deps`.

## The casting sheet

```json
{"style": "...", "pose": "...",
 "figures": {"lord": {"name": "Lord Aurel Varga", "look": "...", "rig": "biped",
                      "clips": ["idle", "walk", "slash"], "size": "medium", "tall": 1.1}}}
```

A painting's text is style + look + pose. `rig`: `biped` (clips from `idle`, `walk`, `slash`, `hurt`, `fall`) or
`quadruped` (`walk` only). `size` defaults to medium and `tall` to 1.0. A figure may give its own `style` and
`pose`, used in place of the sheet's (the wolf: an animal seen from the side, not a person in an A-pose). A
figure's `"face": [x, y, w, h]` (fractions of the painting) is where `face` cuts its head and shoulders when the
default box (the top middle of a front-on painting, `tools/figures/face.py` DEFAULT) does not fit.

### Props (paid: 30 credits each)

```json
"props": {"ash-stake": {"name": "ash stake", "prompt": "a short sharpened wooden stake ..., single object, plain background", "length": 0.3}}
```

A thing that changes hands, made from words as the pie and the weapons were (docs/notes/pie.md): `prop` sends one
Tripo v3 text-to-model call (`v3.1-20260211`, texture on, PBR off, `texture_quality: detailed`, `face_limit: 20000`)
under the rules of `model` (the state file `<id>.state.json`, the spend lines, one try, `--again` with new words),
saves `art/kit/raw/<world>/<id>.model.glb`, shrinks it (free: base colour only, `gltf-transform center --pivot
below`, `optimize` meshopt and WebP 1024) to `art/kit/models/made/<id>.glb`, and prints the `skins.json` and
`items.json` entries to write by hand (a grip, rest and turn are set by eye on `web/dev/weapons.html`). A made prop is
never sent again; a lost shrunk file is made again for free. `length` (a part of the figure's height) defaults to 0.3.
`plan` lists each prop with its price; `paint` and `model` refuse a prop id.

### Variants (free)

```json
"variants": {"grave-brute": {"of": "risen-dead", "name": "the grave brute", "tall": 1.3, "tint": "#806a56"}}
```

The same model as a figure of the sheet with its own `size`, `tall` and `tint` ("#rrggbb", multiplies the model's
colours): a bigger, darker or paler tier of a common foe for no new model (`docs/contracts.md` 1.4). `of`, `name`
are required; `size`, `tall`, `tint` are what differs (left out: the model's). `adopt <world> <variant id>` writes
`{"of": "<world>/<of>", "tall": ..., "tint": ..., "looks": <placeholder>}` (it stops when the model's own entry is
not adopted yet; name both in one `adopt` and the figure goes first); `plan` lists it as "variant of <id>" with
nothing to pay; `paint`, `model` and `shrink` refuse it. Choose the tint by looking at the three side by side at
play zoom; a multiply only darkens, so a "pale" tint is a light cold colour (#d4e0ee), not white. Its weapon is
what the person `holds` in the act, never in the entry.

## Money

- `paint` and `model` refuse without `--yes` (the owner's words for this run) and `--cap` (credits, or `$` dollars;
  a picture's cap is in dollars). They say what the run costs before they spend.
- Before each call the tool appends its row to the spend file (`docs/spend.md`: when, job (cap), service, what,
  expected, real) and fills in the real after it: Tripo's balance before minus after, Gemini "about $0.06".
- It stops before a call that would pass the cap (all calls of one command together).
- One try a step. A failed step needs `--again` and words other than those of the failed try. `paint --again` on a
  painted figure first sets the old try aside as `<id>.old<n>.*` (painting, state, Tripo files).

## Files

`art/kit/raw/<world>/`: `<id>.jpg`, `<id>.model.glb`, `<id>.rig.glb`, `<id>.rigged.glb` and `<id>.state.json`. The
state file has the format of the lead's first script (`start_balance`, `token`, and per step `task_id`, `before`,
`expected`, `done`, `output`, `credits`, `after`), so a figure that script began is taken over: a step sent and not
finished is waited for and never sent again; a done step whose file is missing is fetched again for free. Never run
that script and this tool on one figure at once.

## Code

One job a file: `cli.py` (the commands), `casting.py`, `chain.py` (Tripo's steps), `tripo.py`, `gemini.py` (the one
Gemini call, shared with `tools/pictures`), `web.py` (the only network door; tests pass a fake), `money.py`,
`ledger.py` (the spend file), `state.py`, `paint.py`, `model.py`, `shrink.py`, `glb.py`, `adopt.py`, `variants.py`,
`props.py`, `prop.py`, `prop_shrink.py`, `prop_plan.py`, `catalog_text.py` (one entry written into the catalogue's
text), `plan.py`, `sheet.py`. Tests: `tests/tools/figures/`.
