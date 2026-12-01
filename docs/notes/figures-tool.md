# Notes: the figure tool (package B, 2026-11-19)

The chain the lead ran by hand (a Gemini painting, Tripo's model, the free rig check, a skeleton and clips, the
shrink, the catalogue entry, a look on the dev page) is now one tool of the campaign engine,
`uv run python -m tools.figures`, driven by a world's casting sheet. No paid call was made in this work: the tests
use a fake HTTP layer, and the proof used only the free commands on the lead's pilot figure.

## What was built

- `tools/figures/` (one job a file, the longest 206 lines; `README.md` beside them): `plan`, `paint`, `sheet`,
  `model`, `shrink`, `adopt`.
- `content/worlds/karnholt-vale/casting.json`: the style and pose texts of the lead's `paint_figures.py`, and
  `lord` (Lord Aurel Varga; idle, walk, slash; tall 1.1), `ilona` (Ilona Dragan; idle, walk) and `risen-dead`
  (idle, walk, slash), their looks from `paint_concepts.py`. The lead adds the others.
- `content/catalog/figures.json`: the entry `karnholt-vale/lord` only, written by `adopt` and then given its looks
  by eye. `adopt` writes one entry into the file's text and leaves every other entry as it is written (some keep
  their lists on one line; a whole re-dump changed 286 lines, so that was backed out).
- `web/dev/figures.html?cast=<key>,<key>[&hold=<item>]` (`castOf` in `web/dev/figures-server.js`): those figures
  in a row, named by the key's last part, neutral, empty hands or that item in every right hand. Without `cast` the
  page is as before. A key or item the catalogue lacks is an error, never left out.
- `.claude/skills/adding-a-figure/SKILL.md`: steps 1 to 3 and 8 rewritten around the tool and `?cast=`, the
  lessons kept, one lesson added (the blade's cut on a Mixamo skeleton, below).
- Tests: `tests/tools/figures/` (42 tests; `dev_cast.test.mjs` is run by `test_figures_dev_page.py`, because the
  node tests of `make check` read only `tests/js/`).

## The money rules, in code

- `paint` and `model` refuse without `--yes "<the owner's words>"` and `--cap` (credits, or `$` dollars; a
  picture's cap is in dollars). They print the run's cost before the first call.
- Before each call a row goes into the spend file (`docs/spend.md` by default; the table of "gothic cast": when,
  job (cap), service, what, expected, real); the real is filled after it: Tripo's balance before minus after and
  the task id, Gemini "about $0.06" with its token counts. A new table (with a `### tools.figures: <job>` heading)
  starts only when the file does not already end in a table.
- The cap counts every call of one command; a call that would pass it is not sent.
- One try a step. A failed step needs `--again` and words other than those of the failed try (the words are kept in
  the state file beside each try). `paint --again` on a painted figure first sets the old try aside as
  `<id>.old<n>.*` (painting, state file, Tripo's files), so the new painting's chain starts afresh.
- The state file keeps the format of the lead's `tripo_figure.py`. A step sent and not finished is waited for and
  never sent again; a task still running after 25 minutes stays "sent" for the next run; a done step whose file is
  missing (Tripo's links die in 5 minutes) is fetched again from its task for free. A step an earlier run sent gets
  its own spend row, marked "(sent by an earlier run)".

## The checks (real output)

`nice -n 19 uv run pytest -q tests/tools/figures`:

```
..........................................                               [100%]
42 passed in 1.11s
```

`uv run python -m game.content check`:

```
The content is sound.
```

`nice -n 19 make check` (exit 0): `569 files left unchanged` (format touched no file of the other agents),
`All checks passed!` (ruff), eslint clean, `2440 passed in 54.23s` (pytest),
`ℹ tests 1525 ℹ pass 1525 ℹ fail 0` (node).

## The proof (free)

`plan karnholt-vale` read the lead's state files as they are (the lord, then Ilona and the risen dead, which his
script finished while this work ran): "Tripo chain done; to shrink; left: nothing to pay" for each.
`shrink karnholt-vale lord`: 3.9 MB to 476 KB, `art/models/karnholt-vale/lord.rigged.glb`, clips idle, slash,
walk and 65 bones kept, meshopt and WebP. `adopt karnholt-vale lord`: clips `idle`, `walk`, `attack`, the four
`mixamorig:` bones, front 270, size medium, tall 1.1, the placeholder looks; then the looks were written by eye
and a second `adopt` kept them.

On `web/dev/figures.html?cast=karnholt-vale/lord,runaway-bestiary/roman` (headless screen on the test machine, muted, port
9402; served by `tools/devserve.py` on 8823; both stopped by PID afterwards, and the remote proxies of 8823 and
8824 stopped by PID) the lord stands centred on his ring, faces south, a little taller than Roman, with no board
error. Screenshots in `recordings/figures/karnholt-vale/` (git-ignored, in this worktree):

- `lord-roman-front.png`, `lord-roman-otherside.png` (his left side), `lord-roman-back.png`, `lord-close-front.png`
- `sword-idle-front.png`, `sword-idle-side.png`, `sword-idle-top.png` (`&hold=longsword`)
- `sword-walk-600ms.png`, `sword-walk-1100ms.png`
- `sword-cut-260ms.png`, `sword-cut-400ms.png`, `sword-cut-520ms.png` (the blade's attack)
- `sword-slash-clip-450ms.png`, `sword-slash-clip-700ms.png` (the body's own slash clip, `use: 'claws'`)
- `sheet-page.png` (`sheet karnholt-vale`: the three paintings side by side)

### How the longsword sits in the hand

- Idle: good. The grip is in the closed right hand just behind the guard, the blade points forward and about 20
  degrees out to his right (Roman's points nearly straight forward), level, at hip height.
- Walk: good. The sword rides the hand through the arm's swing; when the arm swings back the blade tips up to about
  30 degrees. Nothing passes through the body.
- The body's slash clip: the sword rides the hand in both hands overhead, then down as he bends double (the lesson
  of the clips: why a blade does not play that clip).
- **The blade's attack is wrong.** A blade plays no clip: the arm should turn about its shoulder and the weapon
  move with it (`weapon-moves.js` "cut"). On the lord the arm does not move and the sword leaves the hand: at the
  wind-up (260 ms) it floats above his right shoulder with the hand at his side, at the blow (400 ms) it hangs in
  the air in front of him, point down, and stays there until the cut ends. The cause: `web/js/board/figures/
  weapon-pose.js` line 21 finds the upper arm by `/upper_?arm/i`, and Mixamo names it `mixamorig:RightArm`, so the
  figure counts as having no arm and the holder moves alone, as on a static figure. The fix (not in this work's
  files): let that match also take Mixamo's `RightArm` and `LeftArm` (not `ForeArm`), then look again at all
  three moments. Every figure of this campaign has this skeleton, so every blade, axe, mace and dagger attack is
  affected.

## What still looks wrong or is not done

- The blade's attack on a Mixamo skeleton (above): for the owner of `web/js/board/`.
- The content check does not stop on the placeholder looks "LOOK AT THE MODEL AND WRITE THIS" (it said "The
  content is sound" with it). `game/content/check*.py` belong to the other agent; a rule there ("a figure's looks
  is not the placeholder") would make the stop real. Until then `plan` shows "looks to write".
- The quadruped (the wolf) is untried: its rig model is the old project's `v2.5-20260210` (the old code: biped
  `v3.0-20260909`, every other type `v2.5`), and its bones in `adopt` are the old Tripo quadrupeds'
  (`tripo::Head_1`, `tripo::Spine_2`). If the real file names them otherwise, `adopt` stops with the missing name.
- Ilona, the risen dead, Tobias and Abram are modelled by the lead's script and not shrunk or adopted; Tobias and
  Abram have no row in the casting sheet yet.
- `tools/eye.mjs` syncs `web/` from the worktree that starts a screen into the one shared `~/ai-dm-runner` on
  the test machine: two worktrees using screens at once would draw each other's code.

## Decisions taken

- The cap counts one command's calls (the lead gives the cap of each run); spending is counted by the calls' own
  costs, not by the account balance, so a figure the lead's script makes at the same time does not eat this run's
  cap. The spend rows still read the balance before and after, as the brief says.
- A figure that stops (refused rig check, failed task) stops alone; the command goes on with the other figures and
  ends with exit code 1. A missing `--yes`, a cap that would be passed, or `--again` without new words stops the
  whole command (exit 2).
- The rig check (free) gets a spend row too, as the pilot's did. The upload and the balance reads get none.
- `shrink` does no `gltf-transform center` on a rigged file (the old `rig_models.py` did none; the board stands a
  model on its feet and hips itself), keeps only the base colour map, and runs optimize with `--simplify false
  --join false --flatten false --instance false`. The skill says so.
- `adopt` keeps a written `looks`, a `front` set by eye, `hide`, `emotes` and any other key; it rewrites `file`,
  `size`, `tall` (from the sheet), `moves`, `clips` and `bones` (from the file). It reads clips and bones with
  `game/content/glb.py`, the same reader the content check uses.
- The JS test of `?cast=` lives in `tests/tools/figures/` (my folder) and pytest runs it, so `make check` covers it
  without a new file in `tests/js/`.
- The lord's looks name what three sides show; the signet ring is left out (too small to read at play zoom).

## The lead's next commands

Add the other figures' rows to `content/worlds/karnholt-vale/casting.json` first (Tobias and Abram too, so the tool
can shrink and adopt them). Then, with the owner's words for that run:

```
uv run python -m tools.figures plan karnholt-vale
uv run python -m tools.figures paint karnholt-vale emeric marta pell --yes "<the owner's words>" --cap '$0.20' --job "gothic cast"
uv run python -m tools.figures sheet karnholt-vale          # recordings/figures/karnholt-vale/sheet.html for his approval
uv run python -m tools.figures model karnholt-vale emeric marta pell --yes "<the owner's words>" --cap 270 --job "gothic cast"   # 85 + 85 + 95 if only Pell has slash
uv run python -m tools.figures shrink karnholt-vale ilona risen-dead tobias abram emeric marta pell
uv run python -m tools.figures adopt karnholt-vale ilona risen-dead tobias abram emeric marta pell
```

Then look at each on `/dev/figures.html?cast=karnholt-vale/<id>,runaway-bestiary/roman` from three sides, write
its `looks`, and run `uv run python -m game.content check`. A refused rig check: `paint ... --again` with new words
for that figure, once.
