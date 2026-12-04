---
name: playing-two-screens
description: Use when a change touches play (turns, the DM, travel, cutscenes, the play screen), or when you judge a playtest against docs/acceptance.md.
---

# Playing two screens

Nothing is done before two seats played it (LESSONS O24). Playtests are free: GLM (flat subscription), `VOICE=off`
or Kokoro, pages muted. Never ElevenLabs or Gemini in a playtest. Never the owner's Chrome (O29).

## The seats

- Host: `http://localhost:8800/?mute=1&speed=6&name=Roman`
- Guest: `http://guest.localhost:8800/?mute=1&speed=6&name=Nina&client=guest-1`
- A watcher with no seat (the owner's spectator page): `http://watch.localhost:8800/?mute=1` (R18)

`?mute=1` silences the page, `?speed=6` plays muted lines six times faster, `?client=` sets the page's player id.

## Steps

```
tools/playthrough/server.sh <run>                       # port 8800, VOICE=off, saves in recordings/wiring/<run>/
uv run python -m tools.playthrough.slice --run <run>    # the slice, lobby to the Underburrow
uv run python -m tools.playthrough.break_it --run <run> # invent, talk, befriend, split, walk away, the camera
                                                        # turned behind the well
tools/playthrough/server.sh <run> stop
```

- `slice` and `break_it` start and stop their own two screens (ports 9395 host, 9396 guest). Do not start other
  screens meanwhile (R1). `RUNS=recordings/fix-3 tools/playthrough/server.sh <run>` puts the run in another folder;
  give `slice` the same `RUNS`.
- Bots only, no screens (fast, for numbers such as fight balance, R10). `slice_bot` starts nothing: start
  `tools/playthrough/server.sh <run>` first, then
  `uv run python -m tools.playthrough.slice_bot --port 8800 [--pace] [--out recordings/playthrough]`.
- Voices: `VOICE=kokoro tools/playthrough/server.sh <run>`, then
  `uv run python -m tools.playthrough.voice_watch --port 8800 --out recordings/<run>-voices --seconds 1200`.
  Never judge voice speed while builders run (R11).
- By hand: `node tools/eye.mjs start 9395`, `go "<host url>" 9395`, `eval "dm.latest().fight" 9395`,
  `eval "dm.click([10, 17])" 9395`, `shot recordings/<run>/h01-host.png 9395 1440 900`, and stop it after.

## What a run leaves (`recordings/wiring/<run>/`, or under `RUNS`)

- `report.md`: what the slice promised and whether it happened, seconds per DM answer, "who speaks" per screen,
  and every step: what was sent, the lines that came back, the checks, both screenshots.
- The checks after every step: both streams saw the same `v` with the same `fight.current`; nobody speaks who is not
  in that beat's `state.figures` (or the narrator, or a hero); outside a fight no snapshot has a `fight`.
- `beats.jsonl`, `moments-<screen>.jsonl` (what each screen showed as each beat began), `server.log`, shots
  `NN-<step>-<screen>.png`, held lines `NN-lineSEQ-*`, rolls `NN-rollSEQ-*`.

## Judging

1. Go through `docs/acceptance.md`: the seven failures, then the slice end to end. Write held or not for each, with
   the shot or the beat number.
2. Open the shots at close range, both screens. Read `server.log` for "repair:" and dropped lines.
3. Before calling a line an invention, check it against the content (`looks`, `about`, the sets) and the beats (R19).
4. Report the run folder, the promises, and what failed, each with its evidence.

## Good looks like

All promises in `report.md` held; both screens show the same fighter in the same `v`; no toast "The DM lost the
thread"; every speaker stands on the board; the party arrives together and the cutscene shows them all.

The order on screen holds (the curtain: `web/js/play/curtain.js`, docs/SPEC.md section 7). At Begin, at Load game,
at Continue on the title and at every cutscene: no control shows over an empty or loading board, the board does not
flash between two paintings, and the painting goes only when the board stands. Look at the first seconds after
Begin and at the seconds after the last line of a scene, on a page loaded fresh (a page that played before has the
board in memory and hides a late load).

## Mistakes already made

R4 (screens opened before an edit), R6 (a black board, cause only in the console: read `eye.mjs logs`), R10 (fight
numbers trusted after one run), R19 (findings that were wrong), R20 (state carried into the next zone);
`break_it` once said "I'm done" before it attacked, so its attacks were refused as out of turn.
Also R24: New game was never pressed on an open screen. Press every control on a real screen with a second one
open.
Also R26: nobody played on after a lost fight, so heroes at 1 HP met the next blow. Lose a fight on purpose (both
heroes pass until they are down) and play into the next one.
Also R43: a run writes only into its own folder (`server.sh` gives it its own root and the free brain); check that
before the first run of a feature that writes a new file.
Also R40: New game in mid-fight left End turn dead in the next fight. Press New game in the middle of a fight and
play the next fight too. R41: change a table setting (the difficulty) while the DM is thinking and read the next
roll.
Also R39: a run folder with an old save in it played the old content. Give every run a new name, and read the
bonus and the AC on the rolls against the content.
Also R37 and R38: read the DM's lines against the rolls that follow them, and read every word on a roll card (it
said "null" after each miss for a day).
Also R36: a check that compared snapshots by identity never ran in the real game; at each turn start check on
both screens (and at 1024x768) that no fighter or plate is under a page part.
Also R28: two runs are too few to judge a fight's odds. Count them: `.venv/bin/python -m tools.odds --opening all`.
Also R50: the slice clicked the old turn bar's buttons after the panel replaced them, and passed a fight with no
hero attack. After a page change grep `tools/playthrough/` for the old selectors; read the hero rolls in `beats.jsonl`.
