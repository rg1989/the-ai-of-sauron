# The soundtrack tool

A world's music and ambience from its music sheet, `content/worlds/<world>/music.json`: the old game's tracks where
they fit, Lyria for the rest. Part of the campaign engine (`CLAUDE.md`); the design is in `docs/notes/music.md`.

```
uv run python -m tools.music plan  <world>            free: every zone, place, state and cutscene; what is left
uv run python -m tools.music adopt <world> [id...]    free: copy the tracks taken from the old game's archive
uv run python -m tools.music make  <world> [id...] --yes "<owner's words>" --cap '$0.80' [--again] [--job <name>]
uv run python -m tools.music sheet <world>            free: recordings/music/<world>/sheet.html, to listen
```

`--content`, `--music`, `--archive`, `--spend`, `--credits`, `--recordings` (before the command) move the roots;
tests use them through `Deps`. The archive is `archive/old-project/music/` of this checkout or of a folder above it
(a worktree reads the main checkout's); it is only read.

## The sheet

```json
{"tone": "Gothic horror in a mountain village of about 1750 ...",
 "tracks": {"village-dread": {"kind": "music", "place": "village", "mood": "dread", "prompt": "Place: ... Mood: ..."},
            "village-combat": {"kind": "music", "place": "village", "mood": "combat", "from": "battlefield/combat/combat-dread"},
            "winter-wind": {"kind": "ambience", "prompt": "Winter wind over a mountain village ..."}}}
```

A music track is filed at `music/<place>/<mood>/`, an ambience loop at `music/ambience/<mood or id>/` (the folders a
zone, a place or a cutscene names: `game/content/check_music.py folder_of`). A made track is `<id>.mp3`; an adopted
one keeps the archive's file name. `from` is `<archive place>/<mood>` when that folder holds one track, else
`<place>/<mood>/<file name without .mp3>`. The words sent are the old prompts' proven form: for music
"Instrumental background music for a tabletop fantasy RPG scene. <prompt> <tone> No vocals. Steady and loopable,
sits under spoken narration."; for a loop "An ambient soundscape ..., no music at all. <prompt> <tone> A soundscape
only: no melody, no instruments, no voices, no rhythm. Steady and seamlessly loopable ...".

## Money

`make` is the old game's call (`archive/old-project/code/dm/media/music.py`: `lyria-3.5` generateContent through
`GEMINI_API_KEY`, the audio as inline data), $0.08 a track (the old project's estimate; the API gives no price), under
the figure tool's rules (`tools/figures/money.py`): no call without `--yes` and a cap in dollars; a row in the spend
file before each call and its real after (`### tools.music: <job> (<cap>)`); the run stops before a call that would
pass the cap; a made track is never sent again; one try a track, a second needs `--again` and new words (a made
track's old file is set aside as `<id>.mp3.old<n>`, out of the library). Tries are kept in `music/<world>.tries.json`.

## Code

`cli.py`, `roots.py`, `deps.py`, `sheet_file.py`, `archive.py`, `status.py`, `wants.py` (what the game asks for, as
`web/js/play/music-choice.js` chooses), `plan.py`, `adopt.py`, `credits.py`, `lyria.py`, `make.py`, `tries.py`,
`page.py`. Tests: `tests/tools/music/` (a fake HTTP layer; nothing touches `music/`, `docs/` or `recordings/`).
