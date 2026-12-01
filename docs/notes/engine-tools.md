# Notes: the campaign engine's missing tools (package G2, 2026-11-19)

The first slice of The Invitation was built with five jobs done by hand or by scratch scripts
(`docs/notes/karnholt.md`, "What the engine cannot do"). Each is now a tool of the campaign engine. No paid call of any
kind was made in this work, not even a balance read: every paid path is tested with a fake HTTP layer, and the proofs
used only the free commands.

## The order for the next campaign

1. Write `content/worlds/<world>/casting.json` and `pictures.json` (the folder may exist before the world).
2. `uv run python -m game.content new world <world> --act <act> --zone <zone>`: it keeps the sheets.
3. `uv run python -m tools.pictures plan <world>`, then `paint` with the owner's words (the cover and the cards, the
   zones' grounds with their kit index entries), `sheet` for his look.
4. `uv run python -m tools.figures plan <world>`, `paint`, `sheet`, `model`, `shrink`, `adopt`; `prop` for the things
   that change hands.
5. Lay the zone; look at it on `web/dev/board.html?zone=<zone>&world=<world>`.
6. Name the zone's music (`"music": {"place", "explore"}`, a place indoors its own).
7. `uv run python -m tools.odds --campaign <act> --foes <id,...> --all-levels` for each fight.

## What was built

1. **Pictures from a sheet** (`tools/pictures/`, 10 files, the longest 126 lines; `README.md`). `plan`, `paint`,
   `sheet`. A cover, cutscene or interlude card goes to `art/cutscenes/<act>/<card>.jpg`, a ground card
   `ground-<zone>` to `art/kit/grounds/<zone>.jpg` with `content/kit/index.json` `grounds.<zone>` (file, the real px read
   from the JPEG's head, sha256, bytes, usd 0.06, made); the index is rewritten in its own form (indent 1), so no other
   entry changes. The Gemini call is the figure tool's one function (`tools/figures/gemini.py paint(web, key, text,
   aspect)`); the money rules, the spend file (rows under `### tools.pictures: <job>`) and the roots are the figure
   tool's. `pictures.json` got `"act": "the-invitation"`.
2. **Props from words** (`tools/figures/props.py`, `prop.py`, `prop_shrink.py`, `prop_plan.py`). `"props"` in the
   casting sheet; `prop <world> <id...>` sends Tripo v3 text-to-model through the chain's own `step` (state file, spend
   rows, one try, `--again`), shrinks into `art/kit/models/made/<id>.glb` and prints the two entries. `plan` lists the
   props. A figure may give its own `pose` and `style`. The karnholt sheet got `ash-stake`, `hand-mirror` and `wolf`.
3. **Odds for any fight** (`tools/odds_campaign.py`, `odds_campaign_table.py`, `odds_table.py`). `--campaign <act>
   --foes <id,...>`; without `--campaign` the pie fight as before (its tests hold its numbers and pass unchanged).
4. **Small gaps.** (a) `new world` in a folder without `world.json`, its files kept; an act file already there is
   refused, never written over. (b) `web/dev/board.html?zone=<id>&world=<world>` (`web/dev/board-query.js`; the
   camera opens on the zone's first hero spawn when the page knows no start for it). (c) `docs/SPEC.md` 12 has a table
   of every `new` command and every tool; `content/README.md` lists them.
5. **Zone music**, in the shape the lead sent mid-work. The library is `music/<place>/<mood>/<file>.mp3`, listed by the
   server at `GET /music/library.json` (`game/server/music_library.py`, one rule in `game/server/files.py`). A zone says
   `"music": {"place": "village", "explore": "grim"}` (`Zone.music`); a named place may say its own (`places[].music`).
   One pure function chooses: `trackFor(library, zoneMusic, placeMusic, state)` in `web/js/play/music-choice.js`
   (`stateChain` and an empty `FALLBACK` table where the next package puts boss -> fight -> danger; a place's music is
   asked first, then its zone's, for each state). The player (`music-player.js`) only plays: a new folder fades in over
   3 s as the old fades out, one track loops, several play in turn, it ducks to 0.12 of its volume under every voice
   line (the old game's DUCK), a hush (the menus, a cutscene's title card) fades it out and pauses it. The wiring
   (`zone-music.js`) follows the shown state; `page-music.js` adds it to the title music's object, so the backdrop,
   Settings > Sound (the music volume), the voice's mute (Sound off), `?mute=1` and the first click reach both, and
   `dm.music().zone` shows it. `game/content/check_music.py` is hooked into the content check. The zone's `ambience`
   field was left alone.

## Checks (real output)

```
uv run python -m game.content check                    The content is sound.
nice -n 19 uv run pytest -q                            2660 passed in 57.40s
nice -n 19 node --test "tests/js/*.test.mjs"           tests 1579, pass 1579, fail 0
uv run ruff check game tests tools                     All checks passed!
uv run ruff format --check game tests tools            649 files already formatted
npx eslint web/js tests/js tools                       (clean)
npx prettier --check "web/**/*.{js,css,html}" ...      All matched files use Prettier code style!
```

New tests: `tests/tools/pictures/` (23), `tests/tools/figures/test_figures_props.py` (10),
`tests/tools/test_odds_campaign.py` (8), `tests/content/test_new_world_folder.py` (3),
`tests/content/test_check_music.py` (8), `tests/server/test_music_library.py` (4), `tests/js/music-choice.test.mjs`
(6), `music-player.test.mjs` (10), `zone-music.test.mjs` (6), `page-music.test.mjs` (2),
`board-dev-query.test.mjs` (3).

## The free proofs

- `uv run python -m tools.pictures plan karnholt-vale`: 7 cards, each "painted", "Left to pay: 0 pictures (about
  $0.00)". `sheet karnholt-vale` wrote `recordings/pictures/karnholt-vale/sheet.html`.
- `uv run python -m tools.figures plan karnholt-vale`: `wolf not painted; no model yet; left: $0.06, 75 credits,
  $0.75`; `ash-stake prop, 'ash stake' length 0.3; no model yet; left: 30 credits, $0.30`; `hand-mirror ... length
  0.2 ... 30 credits, $0.30`; "Left to pay: 1 picture (about $0.06) and 135 credits, $1.35".
- `uv run python -m tools.odds --campaign the-invitation --foes henrik --all-levels` (`recordings/engine-tools/
  henrik-odds.txt`): every worst and median of the builder's table in `docs/notes/karnholt.md`, the same numbers
  (story plain blow 94.5% / saw 95.1%, ..., hard best blow nina+rue-cinderwhistle 85.2%). The one difference: for
  "saw best", where every pair wins 100.0%, the tool names krug-fernhollow+nettle-quickpocket as the worst pair and
  the builder roman+nina: a tie, broken by name here and by order there. The heroes stand as the builder stood them,
  but for the saw opening's second hero, (44,17) here and (44,19) there: the two squares mirror each other about
  Henrik's row and every number came out the same.
- The board page on a muted headless screen (the test machine, DevTools 9408, the game server on 8814):
  `/dev/board.html?zone=karnholt&world=karnholt-vale` said "Karnholt: drag pans ...", `boardReady` true, no console
  error. Shots: `recordings/engine-tools/board-karnholt-by-address.png` (the opening view by the pass road),
  `board-karnholt-whole.png` (the village from above).
- The music, the host page of a two-seat game of The Invitation (Roman on the screen and by API, Nina by API; GLM,
  `VOICE=off`; saves in `recordings/engine-tools/music/`), read with `dm.music()`
  (`recordings/engine-tools/music-begin.log`, `music-inn.log`):
  - On the title: the title theme playing, the zone music hushed ("the menus").
  - After Begin: `folder "village/grim"`, track `/music/village/grim/village-grim-1794178361.mp3`, playing, at 0.0216
    (0.18 ducked) while the prologue's lines played, at 0.18 between them. The cutscene `pass-closes`: a fade
    `village/grim -> null "a cutscene card"`, then `null -> village/grim "the card is gone"`.
  - Roman walked into The Last Lantern: `village/grim -> tavern/grim "inside The Last Lantern"`, track
    `/music/tavern/grim/tavern-grim-1794214097.mp3`; out to the door square (18,11): `tavern/grim -> village/grim "zone
    karnholt"`; in again: tavern. The mute button: paused at once, back at 0.18 after. Shot:
    `music-inside-the-inn.png`. No console error.
  - The screen, the server and my two SSH forwards (9408, 28814) and the page proxy on the test machine were stopped by PID.

## The lead's next commands (each needs the owner's words for that run)

```
uv run python -m tools.pictures plan karnholt-vale
uv run python -m tools.pictures paint karnholt-vale <card id> --yes "<the owner's words>" --cap '$0.10' --job "gothic cast"
uv run python -m tools.pictures sheet karnholt-vale       # recordings/pictures/karnholt-vale/sheet.html
uv run python -m tools.figures prop karnholt-vale ash-stake hand-mirror --yes "<the owner's words>" --cap 60 --job "gothic cast"
uv run python -m tools.figures paint karnholt-vale wolf --yes "<the owner's words>" --cap '$0.10' --job "gothic cast"
uv run python -m tools.figures sheet karnholt-vale        # the wolf's painting for his approval first
uv run python -m tools.figures model karnholt-vale wolf --yes "<the owner's words>" --cap 75 --job "gothic cast"
uv run python -m tools.figures shrink karnholt-vale wolf
uv run python -m tools.figures adopt karnholt-vale wolf
```

All seven cards of The Invitation are painted, so `paint` has nothing to do today; a new card is a new entry in
`pictures.json` first. After `prop`, write the two printed entries into `content/catalog/skins.json` and `items.json`
(their `about` says "WRITE WHAT IT IS"), set the grip by eye on `web/dev/weapons.html`, and add the two models to
`content/kit/models/made.json` and `art/kit/models/made/README.txt` as the weapons were.

## Decisions taken

- **A ground painted again gets a new name**, `<zone>-r<n>.jpg`, and the index follows it (LESSONS R13, R48); a scene
  card painted again keeps its name (the act names it) and the old one is set aside as `<card>.old<n>.jpg`. The
  picture tool's tries are kept in `art/kit/raw/<world>/pictures.state.json`. `paint` with no ids paints every card
  not painted. A painted ground the kit index lacks gets its entry for free.
- **The wolf has its own `style` as well as its own `pose`**: the sheet's style says "a realistic adult human ... seen
  straight from the front", which would be paid for and wrong on a wolf. The brief named only a pose; a style of its
  own is the same rule as a picture card's.
- **The props' names and lengths**: "ash stake" 0.3, "hand mirror" 0.2 (of the figure's height). The printed item
  entry is a trinket (`use: "trinket"`, icon `purse`) to be changed by hand if the stake becomes a weapon.
- **Odds placement**: the heroes stand by the first foe's facing (blow: right behind it and the next free square next
  to it; saw: two squares off), from `free_spots`, so no walk through the fog is needed. In `--campaign` mode the
  defaults are every pair, blow and saw, plain and best, 2000 fights a line, and one summary per level, opening and
  policy; the rematch opening is the pie's alone and is refused. A foe must be on the foe side and all foes in one
  built zone.
- **`board.html` without `world`** still shows the first campaign (`dappled-downs`).
- **Music**: a place's music plays while any hero stands in its building (the board's open rule and the server's
  `shut_cells`: the engine's own "inside"); for each state the place is asked before the zone; the first folder named
  decides, and a folder with no track is silence, never a fallback. A cutscene's title card hushes the music only
  while the card shows (the zone's music comes back under the cutscene's lines). The music volume is the title music's
  slider. The library is listed by the server rather than kept in an index file.
- **A tree with no `music/` at all is silent and passes the check** (a fresh clone, a test's game root:
  `tests/table/test_table_cli.py` builds a root with art, data and web only); once `music/` exists, every zone's
  folder must hold a track.
- **The Dappled Downs got music too**: Thimblewick `village/peaceful`, the Underburrow `cave/mysterious`, two tracks
  of the old project copied unchanged from `archive/old-project/music/` into `music/` (the old world's own tracks are
  not in the archive; these are the untagged tracks of the same place and mood, which the old game played for any
  world). The archive was not changed.
- **`web/js/main.js` was changed** (not in my list of files, but the page's music is made there): its import line now
  names `play/page-music.js`, and the line `voice.onMuted(...)` became `addZoneMusic(music, byId("titlecard"),
  {voice, states})`. The file stays at 299 lines and `tests/js/page-wiring.test.mjs` passes unchanged.

## What still looks wrong or is not done

- **`docs/CREDITS.md`** (the lead's) needs a line for the two tracks copied for the Dappled Downs
  (`music/village/peaceful/village-peaceful-1794394773.mp3`, `music/cave/mysterious/cave-mysterious-1794394869.mp3`),
  as it has for the five of Karnholt.
- **Not heard.** Every claim about the music is the page's own state on a muted screen; nobody listened to the levels
  (0.18, ducked to 0.0216 under a voice). The old game's DUCK makes the music almost silent while anyone speaks.
- **The headless screen was allowed to play without a click** (`--autoplay-policy=no-user-gesture-required`). In a real
  browser the zone music, like the title music, waits for the first click or key; the page's "Click to start the
  sound" button is such a click.
- The skill `checking-the-board-on-screen` (not mine) still names only `zone` (thimblewick, underburrow) for the board
  page; it should add `&world=<world>`.
- The wolf's rig (quadruped, Tripo `v2.5-20260210`) and its bones in `adopt` are untried (as `docs/notes/figures-tool.md`
  says).
- Thimblewick and the Underburrow now play music in the first campaign, which they did not before this package.
  The owner has not heard them.
