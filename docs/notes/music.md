# Notes: music that follows the play, ambience, and the soundtrack tool (package M, 2026-11-19)

The owner, 2026-11-19: "a music, background music, that feeds to locations ... if it's a boss fight or we are
approaching danger ... a bit more dramatic. You can generate all this in advance ... some nice music in a pub, if
there is wind sounds ... inside the house should be more quiet" and "some of the music can be taken from that game".
The first state (zone music by place, `docs/notes/engine-tools.md` tool 5) is finished here. No paid call was made:
`make` is tested on a fake HTTP layer only, and every proof below is free.

**Nobody on this project can hear.** Every choice here (which old track a place takes, the words of each track to
make, the levels) was made from each track's recorded place, mood and prompt (`archive/old-project/music/index.json`),
never by ear. The owner's ear decides. The page `recordings/music/<world>/sheet.html` says the same.

## What was built

1. **The state of play picks the mood.** `game/rules/music_mood.py` puts `music` in the snapshot: `explore`;
   `danger` when, outside a fight, a figure of side `foe` stands among the snapshot's figures in sight (the
   snapshot's own `sight.in_sight`: a foe the heroes cannot see does not count); `fight`; `boss` when the fight's
   order holds a person the act marks `"boss": true` (new optional `Person.boss`; nobody is marked in The Invitation).
   Null in the menu. One line in `game/state/view.py` (`**music_mood.block(...)`) adds `music` and `music_scene`.
   The page's table (`web/js/play/music-choice.js` `FALLBACK`): boss to fight, fight to danger, danger to explore;
   for each state the place's music first, then the zone's; a folder named but with no track yet falls back too.
   **No flicker** (`web/js/play/music-mood.js`): a higher word is followed at once; a lower one only after it held for
   `HOLD` = 3 game events, a game event being a shown state with a new `v` or `seq` (the same state shown again is
   none; no clock); going down it lands on the latest word; no word resets to explore.
2. **Ambience.** A zone's `ambience` names its loop, `music/ambience/<name>/` (new `Zone.ambience`); a place may
   name its own. `ambience-choice.js` (pure: outdoor loop, muffled while a hero stands in any building by the board's
   open rule, the place's loop), `ambience-graph.js` (element -> low-pass filter -> gain -> speakers; indoors 700 Hz
   and gain 0.35, gliding), `ambience.js` (two players of `music-player.js`: same fades, Sound off, `?mute=1`, first
   click, which also resumes the audio context). Its own level: Settings > Sound > **Ambience volume**
   (`music.ambience`, localStorage `ambience-volume`). The menus hush it; a cutscene does not.
3. **A cutscene names its track**: `"music": {"place", "mood"}` (new `Cutscene.music`); the snapshot's `music_scene`
   carries it while `game.cutscene` is that scene; the page plays it through the card and the lines (the card no
   longer hushes the music then) and returns to the zone's music after.
4. **The levels in one place**, `web/js/play/music-levels.js`: `MUSIC_LEVEL` 0.18 and `DUCK` 0.12 (the old game's,
   left as they were: 0.0216 under a voice, almost silent), `AMBIENCE_LEVEL` 0.1, `AMBIENCE_DUCK` 0.5, `INDOORS`
   {gain 0.35, 700 Hz}. `music.js` and `music-player.js` read them from there.
5. **The soundtrack tool**, `python -m tools.music plan|adopt|make|sheet <world>` (`tools/music/README.md`), driven
   by `content/worlds/<world>/music.json`. `make` is the old `dm/media/music.py` call exactly (`lyria-3.5`
   generateContent, the prompt as the only part, `x-goog-api-key`, the audio as base64 inline data), $0.08 a track,
   with the figure tool's money rules (`tools/figures/money.py`, `ledger.py`).
6. **The content check** (`game/content/check_music.py`): the moods `explore`, `danger`, `fight`, `boss`; a folder
   with no track is a problem unless the world's music sheet plans it; an ambience name with no loop is silent, never
   a problem (Dappled Downs' `meadow`, `mine`); a place with music or ambience stands in a roofed building; a
   cutscene's track exists or is planned.
7. **The sheets**: Karnholt Vale (16 tracks: 6 adopted, 10 to make) and the Dappled Downs (2 adopted, none to make).
   `karnholt.json`: ambience `winter-wind`, music `village` with `danger: dread`, `fight: combat`; The Last Lantern
   `tavern/calm` and ambience `hearth`; the church `church/mysterious`.

## Files

New: `game/rules/music_mood.py`; `tools/music/` (16 Python files, the longest `wants.py` 143 lines, and `README.md`);
`web/js/play/music-mood.js`, `music-levels.js`, `ambience.js`, `ambience-choice.js`, `ambience-graph.js`;
`content/worlds/karnholt-vale/music.json`, `content/worlds/dappled-downs/music.json`; this note. Tests:
`tests/rules/test_music_mood.py` (12), `tests/tools/music/` (36), `tests/js/music-states` (7), `music-mood` (6),
`ambience` (8), `zone-music-states` (5), `page-ambience` (2), `settings-ambience` (2); `tests/content/
test_check_music.py` grew from 8 to 14.

Changed (mine): `game/content/check_music.py`, `web/js/play/music-choice.js`, `music-player.js`, `zone-music.js`,
`page-music.js`, `web/js/ui/settings/sound.js` (the ambience row), `docs/SPEC.md` 9 and 12, `docs/contracts.md`,
`docs/CREDITS.md` (a section of the old project's music; the old paragraph's "no screen plays them yet" corrected),
`content/README.md`, the skills `writing-world-content` and `dressing-a-zone`.

Changed in files others are editing (read again right before, only these lines): `game/content/model.py`
(`Zone.ambience`, `Person.boss`, `Cutscene.music`), `game/content/load.py` (`boss=`, cutscene `music=`),
`game/content/zones.py` (`ambience=`), `game/state/view.py` (the import and one line),
`content/worlds/karnholt-vale/zones/karnholt.json` (the `ambience` and `music` lines of the zone, the inn and the
church; the door lines are the other agent's), `web/js/play/music.js` (its default level now from `music-levels.js`).

## Checks (real output)

```
uv run python -m game.content check                        The content is sound.
nice -n 19 uv run pytest -q                                2715 passed in 59.69s
nice -n 19 node --test "tests/js/*.test.mjs"               tests 1609, pass 1609, fail 0
uv run ruff check / format --check (my files)              All checks passed! / 27 files already formatted
uv run ruff check / format --check (model, load, zones, view)   All checks passed! / 4 files already formatted
npx eslint (my page and test files)                        (clean)
npx prettier --check "web/**/*.{js,css,html}" "tests/js/**/*.mjs"   All matched files use Prettier code style!
GEMINI_API_KEY unset; python -m tools.music make karnholt-vale     A paid command needs --yes "<the owner's words
                                                           for this run>". Nothing was sent.   (exit 2)
```

## `plan` (real output, after `adopt`)

```
karnholt-vale: 16 tracks of content/worlds/karnholt-vale/music.json; the tone: Gothic horror in a mountain village of about 1750, early winter at dusk: slow dread, grief and temptation; serious, never comic, courtly rather than loud.
What the game asks for (a state names its folder, or falls back):
  zone karnholt (music village, ambience winter-wind)
    explore  village/grim: plays (1 track)
    danger   village/dread: to make (village-dread); until then village/grim
    fight    village/combat: plays (1 track)
    boss     names none: falls back to fight; plays village/combat
    ambience winter-wind: to make (winter-wind); until then silent
  place The Last Lantern (indoors)
    explore  tavern/calm: plays (1 track)
    danger   names none (the zone's village/dread); plays tavern/calm
    fight    names none (the zone's village/combat); plays village/combat
    boss     names none: falls back to fight; plays village/combat
    ambience hearth: to make (hearth); until then silent (the zone's loop is muffled indoors)
  place The church (indoors)
    explore  church/mysterious: plays (1 track)
    danger   names none (the zone's village/dread); plays church/mysterious
    fight    names none (the zone's village/combat); plays village/combat
    boss     names none: falls back to fight; plays village/combat
    ambience none
  no cutscene names a track of its own
The sheet's tracks:
  village-grim       music    village/grim: adopted (music/village/grim/village-grim-1794178361.mp3)
  village-dread      music    village/dread: to make, $0.08
  village-combat     music    village/combat: adopted (music/village/combat/combat-dread.mp3)
  inn-calm           music    tavern/calm: adopted (music/tavern/calm/tavern-calm-1794394777.mp3)
  church-mysterious  music    church/mysterious: adopted (music/church/mysterious/temple-mysterious-1794394950.mp3)
  churchyard-grief   music    churchyard/grief: to make, $0.08 (nothing asks for it yet)
  churchyard-dread   music    churchyard/dread: to make, $0.08 (nothing asks for it yet)
  churchyard-combat  music    churchyard/combat: adopted (music/churchyard/combat/combat-dread.mp3) (nothing asks for it yet)
  crypt-dread        music    crypt/dread: adopted (music/crypt/dread/crypt-dread-1794394855.mp3) (nothing asks for it yet)
  crypt-combat       music    crypt/combat: to make, $0.08 (nothing asks for it yet)
  crypt-bride        music    crypt/bride: to make, $0.08 (nothing asks for it yet)
  lord               music    themes/lord: to make, $0.08 (nothing asks for it yet)
  romance            music    themes/romance: to make, $0.08 (nothing asks for it yet)
  winter-wind        ambience ambience/winter-wind: to make, $0.08
  hearth             ambience ambience/hearth: to make, $0.08
  crypt              ambience ambience/crypt: to make, $0.08 (nothing asks for it yet)
Left to pay: 10 tracks (about $0.80) (one try each). Left to adopt: 0 (free).
```

```
dappled-downs: 2 tracks of content/worlds/dappled-downs/music.json; the tone: Bright storybook comedy: kind, silly and full of wonder, with real stakes and a warm heart.
What the game asks for (a state names its folder, or falls back):
  zone thimblewick (music village, ambience meadow)
    explore  village/peaceful: plays (1 track)
    danger   names none: falls back to explore; plays village/peaceful
    fight    names none: falls back to danger; plays village/peaceful
    boss     names none: falls back to fight; plays village/peaceful
    ambience meadow: no loop and none planned: silent
  zone underburrow (music cave, ambience mine)
    explore  cave/mysterious: plays (1 track)
    danger   names none: falls back to explore; plays cave/mysterious
    fight    names none: falls back to danger; plays cave/mysterious
    boss     names none: falls back to fight; plays cave/mysterious
    ambience mine: no loop and none planned: silent
  no cutscene names a track of its own
The sheet's tracks:
  thimblewick        music    village/peaceful: adopted (music/village/peaceful/village-peaceful-1794394773.mp3)
  underburrow        music    cave/mysterious: adopted (music/cave/mysterious/cave-mysterious-1794394869.mp3)
Left to pay: 0 tracks (about $0.00) (one try each). Left to adopt: 0 (free).
```

`adopt karnholt-vale` copied four tracks (`battlefield/combat/combat-dread.mp3` to `music/village/combat/` and to
`music/churchyard/combat/`, `tavern/calm/tavern-calm-1794394777.mp3` to `music/tavern/calm/`,
`temple/mysterious/temple-mysterious-1794394950.mp3` to `music/church/mysterious/`) and found two adopted before;
`adopt dappled-downs` found both there. All eight have their line in `docs/CREDITS.md`. `sheet` wrote
`recordings/music/karnholt-vale/sheet.html` (6 players, no script, no autoplay) and `.../dappled-downs/sheet.html`.

## The tracks to make (10, about $0.80)

Each is sent as "Instrumental background music for a tabletop fantasy RPG scene. <prompt> <tone> No vocals. Steady
and loopable, sits under spoken narration." (a loop: "An ambient soundscape for a tabletop fantasy RPG scene, no
music at all. <prompt> <tone> A soundscape only: no melody, no instruments, no voices, no rhythm. Steady and
seamlessly loopable, sits quietly under spoken narration and music."); the tone is the sheet's.

| id | folder | prompt |
|---|---|---|
| village-dread | village/dread | Place: a mountain village at dusk, every shutter barred. Mood: dread, something is near and watching. Low sustained strings, a slow muffled heartbeat on a timpani, a lone church bell far off. |
| churchyard-grief | churchyard/grief | Place: a snowbound churchyard with three open graves. Mood: grief, quiet mourning. A slow solo cello over soft low strings, sparse and cold, long silences between the phrases. |
| churchyard-dread | churchyard/dread | Place: a churchyard at night among leaning gravestones. Mood: dread, the dead are stirring. Dissonant low string clusters, a slow low drum, bowed metal scraping softly. |
| crypt-combat | crypt/combat | Place: a stone crypt under a churchyard. Mood: combat, desperate and close. Driving low strings and heavy frame drums, harsh brass stabs, relentless but never shrill. |
| crypt-bride | crypt/bride | Place: the Varga crypt, the tomb of a vampire lord's bride. Mood: a boss fight with a beautiful, terrible bride. A dark waltz turned violent: a harpsichord and a solo violin over pounding timpani and churning strings, seductive and menacing. |
| lord | themes/lord | Place: a castle lord standing at a village door at night. Mood: courteous, patient menace. A slow, elegant harpsichord minuet over a solo cello, restrained and cold, never raising its voice. |
| romance | themes/romance | Place: a candlelit room late at night. Mood: tender and dangerous, a temptation. A solo violin and a soft piano in a slow minor waltz, warm and intimate with a chill underneath. |
| winter-wind | ambience/winter-wind | Winter wind over a mountain village at dusk: gusts over the roofs and through bare trees, thin snow hissing along the ground, now and then a shutter creaking. |
| hearth | ambience/hearth | Inside a low-beamed village inn at night: a log fire crackling and settling, the quiet of a warm room, now and then a cup set down on wood, the wind faint behind the shutters. |
| crypt | ambience/crypt | A stone crypt underground: still, cold air, slow water drips echoing off stone, a faint low draught, now and then a small stone falling. |

The lead's command (the owner's words for that run; `docs/spend.md` "gothic music" has a cap of $3.00):

```
uv run python -m tools.music make karnholt-vale --yes "<the owner's words>" --cap '$0.80' --job "gothic music"
uv run python -m tools.music plan karnholt-vale
uv run python -m tools.music sheet karnholt-vale     # recordings/music/karnholt-vale/sheet.html, for his ear
```

A failed track needs `make karnholt-vale <id> --again --yes "<new words>" --cap '$0.08'`.

## The two-seat look (free; the test machine, DevTools 9409, server 8815, GLM, `VOICE=off`)

Roman on the muted headless screen (`--mute-audio`; the page without `?mute=1`, so the players and the audio graph
really ran) and by API, Nina by API; saves and logs in `recordings/music/play1/`. **The ambience loops are not made
yet**, so to see the layer work the run's own library copy (`recordings/music/play1/root/music/`, never `music/`)
held two stand-ins, old-game tracks filed as `ambience/winter-wind/standin-wind.mp3` and
`ambience/hearth/standin-hearth.mp3`. Read with `dm.music()` (`01-setup.log` to `07-after.log`):

- After Begin, the village: word `explore`, folder `village/grim`, the wind `ambience/winter-wind` playing at 0.1,
  muffle off (20000 Hz, gain 1); the cutscene `pass-closes` hushed the music while its card showed and it came back.
- Roman inside The Last Lantern (12,11): `village/grim -> tavern/calm "inside The Last Lantern"`, the wind still
  playing but muffled (`hz 700, gain 0.35`), the hearth playing at 0.1 (`inn-inside.png`). Out to (18,12):
  `tavern/calm -> village/grim "zone karnholt"`, muffle off, the hearth paused.
- Roman at (40,18) on the lane: the server said `danger` (Henrik in sight), the page's mood `danger`, the folder
  still `village/grim` (village/dread is not made: the fallback).
- Roman walked on to (44,18), Henrik heard him and the fight began: word `fight`, `village/grim -> village/combat
  "zone karnholt, fight"` (`fight-lych-gate.png`). Nina and Roman attacked; Henrik fell (v 86).
- After the fight: `village/combat -> village/grim "zone karnholt"`, word `explore`, the wind open.
- No console message on the page, no error in `server.log`. The screen, the proxy on the test machine and the two SSH forwards
  (9409, 28815) were stopped; the server by its PID file.

## Decisions taken

- **The hold lives on the page**, not the server: the snapshot stays a pure function of the game (no memory beside
  the save), and every screen sees the same snapshots, so every screen holds alike. Three events; the test feeds
  seeded `(v, seq)` stamps.
- **`music_scene` is a second key of the snapshot** (from the same one line of the view), not a field of the
  cutscene beat: a screen that reconnects mid-scene gets it, and `stagehand.py` and `main.js` stay untouched.
- **A folder named but not made falls back** (the first package said a folder with no track is silence): the zones
  can name tracks the sheet plans before the lead makes them. The check accepts a folder only when it holds a track
  or the world's sheet plans it, so a typo is still a problem.
- **Inside, for the ambience, is any building a hero stands in** (the board's open rule), the place's loop only in
  its own building.
- **The ambience ducks to half under a voice** and keeps playing through a cutscene; the menus hush it.
- **The inn takes the old game's `tavern/calm`** (made with no campaign tone: a calm tavern) rather than a new
  track: it is a pub's quiet music and free. If his ear wants the fire and the fiddle, add a made track to the sheet:
  "Place: the one warm inn of a frightened mountain village, a fire burning. Mood: warm, quiet and human. A lone
  fiddle and a hurdy-gurdy playing softly by the hearth."
- **The church takes `temple/mysterious`; the village and churchyard fights `combat-dread`** ("Dark fantasy combat
  music: low choir chanting without words, heavy percussion, dissonant cellos"): the closest recorded prompts to the
  tone. `village/grim` and `crypt/dread` were kept from the first package.
- **File names**: a made track is `<id>.mp3`; an adopted one keeps the archive's name (its origin shows in the
  library); tries in `music/<world>.tries.json` (a file at the library's top is no track); a track made again is set
  aside as `<id>.mp3.old<n>` (not `.mp3`, so the folder does not play it in turn).
- **The archive root** is found in the checkout or a folder above it (a worktree reads the main checkout's).
- **The player's race fixed**: a hush that came while `play()` was still resolving left the track playing at 0;
  the start now settles to the level it should have (a hush fades it out and pauses it).
- The mood folder words are the old game's (`grim`, `dread`, `combat`, `calm`, `mysterious`), the new ones `grief`
  and `bride`, and `themes/` holds the cutscene themes.

## What still looks wrong or is not done

- **Not heard.** Every level and choice is unheard. The old duck (0.12) makes the music almost silent under a voice.
- **Until `make` runs**, Karnholt has no ambience at all, the village's danger plays `village/grim`, and inside the
  inn a danger plays the inn's calm music (its zone's danger folder is not made).
- **After a fight the music waits for three events.** With the DM's closing lines that came at once in the play;
  if nothing at all happens after a fight, the fight music goes on until something does (no clock, by design).
- In a real browser the audio context is made at load and Chrome warns that it may not start before a click; the
  first click resumes it (the headless screen allows sound without a click). Old outdoor elements stay connected to
  the graph after a zone change (a few small nodes).
- On the 1440x900 fight shot (`recordings/music/play1/fight-lych-gate.png`) the "Click to start the sound" button
  covers the right end of the Send button. Not this package's part; worth a look by its owner.
- No cutscene names a track and nobody is a boss yet (the lead marks Lady Sabine; the churchyard and crypt zones
  are the next package's: their tracks are listed "nothing asks for it yet").
- The old copies `music/tavern/grim/`, `music/temple/mysterious/` and `music/castle/mysterious/` are in no sheet.
