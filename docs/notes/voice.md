# Notes: voices and speech to text (`game/voice/`)

Files: `game/voice/{__init__,audio,tags,kokoro,engines,speaker,stt}.py`, `tests/voice/` (84 tests),
`tools/voice_check.py`. Nothing was added to `game/state/model.py` or `game/content/model.py`.

## What is built

- `audio.py`: `RATE = 24000`, `to_wav(pcm)`, `silence(seconds)`, `pcm_ms(pcm)`, `wav_ms(wav)`. This is the old `to_wav`
  plus the length helpers.
- `tags.py`: ported from the old code: `clean`, `thin_pauses` (at most one pause in a line, never at the start or the
  end), `whispers`, `unwhisper`. New: `prepare(mood, text, *, may_whisper)`, `spoken(text)` (the words with no tags)
  and `pause_seconds(text)`.
- `kokoro.py`: `VOICES` (the 27 graded ids as `Voice(grade, hz, band, words)`: the table to cast from, not a gate),
  `MOODS` (pace, end mark, prosody donor), pauses as real silence, a 0.3 donor blend, blends "a+b(+c...)" as the
  mean of their parts. `KokoroEngine` loads the model lazily, once (with a lock and 4 intra-op threads), and makes
  one line at a time. `bases(voice)`, `MODEL_FILE`, `VOICES_FILE`.
- `engines.py`: `SilentEngine` (0.25 s of silence per line) and `make_engine(name, kokoro_dir)`. There is no fallback
  between engines.
- `speaker.py`: `Speaker`, one daemon worker thread that voices lines in submit order.
- `stt.py`: Parakeet first, then Groq Whisper (only when a key is set). No Gemini.
- `tools/voice_check.py`: makes one line per voice into `recordings/voices/<id>.wav` with the real model. It never
  plays sound.

## Interfaces other packages use

```python
from game.voice.engines import make_engine, SilentEngine
make_engine(name: str, kokoro_dir: Path) -> Engine
#   name "kokoro" | "off" | "silent". Missing Kokoro files raise FileNotFoundError; any other name raises ValueError.
#   Engine: .name, .warm() -> None, .synth(text, mood, spec) -> bytes  (PCM16 24 kHz mono)

from game.voice.speaker import Speaker, NARRATOR            # NARRATOR == "narrator"
s = Speaker(engine, voices: dict, saves_root: Path)        # voices = Content.voices; saves_root = Config.saves
s.submit(game_id: str, seq: int, voice_id: str, text: str, mood: str = "") -> str | None   # "<game>/<seq>.wav"
s.wait(rel: str, timeout: float = 20.0) -> bytes | None    # the WAV; None on timeout, failure, drop or a bad path
s.ms(rel: str) -> int | None                               # real length once made
s.estimate_ms(text: str, voice_id: str | None = None) -> int   # before it is made; uses the voice's speed
s.drop(game_id: str) -> int                                 # queued lines of that game are not voiced
s.close(timeout: float = 30.0) -> None                      # voice what is queued, then stop

from game.voice import tags;  tags.clean(text) -> str       # use it for the line text the beat shows
from game.voice.kokoro import bases;  bases("a + b") -> ["a", "b"]   # splits exactly as check_voices.bases

from game.voice import stt
stt.transcribe(audio: bytes, suffix=".webm", hint="", *, groq_key=None) -> tuple[str, str]  # (text, engine)
#   engine is "parakeet" or "groq". It raises stt.SpeechError when no engine answers. groq_key=None reads
#   GROQ_API_KEY. An empty text is a real answer (silence).
stt.available(groq_key=None) -> list[str]                   # for the start log
stt.warm() -> bool                                           # loads Parakeet; run it in a daemon thread at start
```

## Decisions and why

- **Audio path (fixed, review 1).** A line goes to `<saves_root>/<game_id>/audio/<seq>.wav`, as SPEC section 9 says,
  beside the save `<saves_root>/<game_id>.json`. The relative path stays `<game_id>/<seq>.wav`: it is the tail of the
  URL `/audio/<game>/<seq>.wav`, and the Speaker maps it to the file. The server passes `Config.saves`. The
  constructor argument was renamed `audio_root` -> `saves_root` (no caller existed yet). A game id `heroes` would
  share `saves/heroes/` with the hero sheets (different file names, so no clash); game ids are `g-...`.
- **Which voices are good: one rule (fixed, review 1).** The load check `game/content/check_voices.py` is the rule:
  every base in Kokoro's voices file (54 ids, `am_adam` and 26 other-language ones too), lang `en-us`/`en-gb`, speed
  0.5 to 2.0. `KokoroEngine.synth` now voices every voice of the loaded file and blends of any number of parts
  (spaces around `+` allowed), so a spec that passes at load never fails in play (before: the 27-voice table only).
  The content check is not my file, so the engine agrees with it; `test_voice_agreement.py` runs both on the same
  specs. `catalog.py` (a second rule set, no caller) is deleted; `tools/voice_check.py` uses the content check.
  A stricter check (only `kokoro.VOICES`) would still agree. A missing voice raises `ValueError`, naming it.
- **Path safety.** `submit` refuses a game id that does not match `[A-Za-z0-9_-]{1,80}` and a seq that is not an int
  of 0 or more (ValueError). `wait` and `ms` accept only `<game>/<digits>.wav`, so the HTTP route can pass the URL
  tail to them as it is. Files are written to `.part` first, then `os.replace`.
- **A voice that is not in the catalogue** makes `submit` log one error and return `None`. The beat then has
  `audio: null`, and the line plays as text. The worker never casts a voice for an invented speaker (the "Scratch"
  bug in the old project).
- **Whispers** (ported cap): the narrator never whispers. A character may whisper once in 12 seqs of a game.
  Otherwise the whisper tags go, and hushed or murmur words in the mood become "low". A hushed mood with no whisper
  tag also becomes "low", as in the old code.
- **The Speaker cleans the text** (`tags.prepare`); the beat cleans it too, so subtitle and voice match.
- **One line, one file** (until the join stage). A long DM line waited for its whole synthesis before the first
  sound. Now a line is voiced as sentence clips: see "Sentence clips" below.
- **Failure.** A failed line logs one error and finishes as `None`; the queue goes on. No engine fallback.
- **`drop`** marks only lines not yet started; the line in hand finishes; later lines are voiced again.
- **Lines made before a restart** are still served: `wait` and `ms` read the file on disk.
- **`estimate_ms`** is `len(spoken text) / 15 / speed + pause seconds`, and never less than 250 ms. 15 chars/s is
  measured: 16.5 on 63-char lines and 14.3 to 14.8 on short DM lines. The estimate does not include the mood's pace.
- **Environment.** No module reads an environment variable except `stt` (GROQ_API_KEY, only when `groq_key=None`).
  `game/config.py` decides the engine name. The Makefile uses `DM_VOICE=kokoro`; the task brief says `VOICE=off`.
  Pass either value to `make_engine`.
- **STT.** Parakeet needs `ffmpeg` on PATH. When ffmpeg is missing, Parakeet is skipped with a clear reason and Groq
  is tried. The hint goes only to Groq (`Names: ...`, at most 800 chars, User-Agent `ai-dm`). There is one
  transcription at a time on the local model. The suffix is cleaned to `.[a-z0-9]{1,5}`, with `.webm` as the default.

## Measured (2026-11-14, this Mac, load average 25-37: other builders' headless Chrome was running)

`uv run python -m tools.voice_check`, slice table (no `voices.json` yet), line "I am <Name>. A pie went missing at
dawn, and nobody saw a thing." (61-67 chars):

| | |
|---|---|
| Kokoro load | 10.6 s (about 1 s on an idle Mac) |
| 14 lines | 55.0 s of speech made in 459.1 s = **0.1x realtime** |
| per line | mean 32.8 s; narrator 62.6 s (first line), nib 27.0, gorp 30.9, snikk 49.5, roman 27.0, granny 20.6, nina 24.5 |
| speech length | 3.1 s (nubbin, 1.1x) to 5.1 s (narrator, 0.86x) |
| Speaker, real Kokoro | 2 short lines ready 30.6 s and 52.5 s after submit (2.9 s and 2.8 s of speech) |
| Parakeet (offline, real) | load 35.8 s; it heard both test WAVs word for word, in 14.3 s, then 5.1 s |
| review fix, real Kokoro (load avg 209) | `am_adam` and `af_heart + bm_fable + jf_alpha` both speak (1.1 s, 1.3 s); load 65.8 s |

These numbers are about 30 times slower than the old idle figure (3.9x realtime, 0.4 s per phrase for Parakeet),
because the CPU was saturated. Re-run `tools.voice_check` on an idle Mac before anyone judges the latency.
The WAVs in `recordings/voices/` are ready for the owner to audition by ear (I did not play them).

## Not done

- No kept-clip cache for the prologue and signature lines (old `kept()`, keyed by engine, voice, mood and text).
  The prologue is voiced again in every game.
- No ElevenLabs engine. It comes later, needs the owner's yes, a concurrency cap of 2 and a character budget.
- The audio folder of a finished game is never deleted. A `remove(game_id)` should be added when games are deleted.
- No Opus or MP3 encoding. The output is WAV, 48 KB per second of speech.
- Kokoro has never been timed on the Linux hub, or on this Mac when it is idle.
- Not in this package: the HTTP routes `/audio/...` (`wait(rel, 20)`, then 404 on None) and `/api/talk` (25 MB and
  30 s caps, seat check), and the voice load check (game/content/check_voices.py, owned by content).

## Sentence clips (join stage, 2026-11-15)

A long line is voiced as sentence clips (`game/voice/clips.py`, `Speaker.submit_clips`; docs/notes/fixes.md "Join
stage" 3): split after `. ! ? ... …` and a space, short pieces joined until a clip has 60 characters or more, the
clips made in order (`<seq>.wav`, `<seq>-1.wav`, ...). The beat carries `audio` (the first clip), `clips` and `ms`
(the sum). The screen plays the clips back to back on the Web Audio clock (`web/js/play/clips.js`): no dropout,
no click, a sentence pause at each seam; a later clip that is late or lost shows nothing. Kept clips of the fixed lines are kept clip by clip.
`VOICE_CLIPS=off` voices a line as one file, only to measure against.

Measured with `tools/playthrough/voice_watch.py` on two runs of `slice_bot --pace` (two bot seats, the live DM,
VOICE=kokoro, no screen played a sound), one after the other, like with like: `recordings/join/voices-before.md`
(VOICE_CLIPS=off) and `recordings/join/voices-after.md`. The Mac was not idle (load average 2.7 to 3.6, the board
builder at work) but not busy either: Kokoro made speech at 4.4x real time in the first run and 4.9x in the second
(77.8 s for 341.9 s of speech; 68.8 s for 335.9 s). "First sound" is the seconds from the beat's arrival to the
first clip's /audio answer, queue included (a reply's lines are voiced one after another). Fixed lines from kept
clips (about 0.01 s) are left out.

| | one file a line | sentence clips |
|---|---|---|
| lines made in the game | 50 | 44 |
| first sound, median / mean / worst | 3.90 / 4.27 / 9.62 s | 2.63 / 3.30 / 9.15 s |
| first sound, lines of 100 characters or more | 4.25 / 4.57 / 7.92 s (12 lines) | 3.14 / 4.23 / 9.15 s (13 lines) |
| the whole line, lines of 100 characters or more | 4.25 / 4.57 / 7.92 s | 4.43 / 4.69 / 9.15 s |
| lines of two clips or more | 0 | 6: first sound median 3.67 s, whole line median 4.80 s |

So with Kokoro at about 4.5x real time the first sound comes about a second sooner (median 3.9 s to 2.6 s), and the
whole line a little later (one more synthesis call per clip). Most DM lines are under 120 characters and stay one
clip. The first sound comes sooner the longer the line: at 0.5x real time a 200-character line (about 12 s of
speech) would take about 24 s before its first sound as one file, and about 8 s for its first 60 to 100 characters
as clips (worked out from the clip lengths; not measured under that load). The worst first sounds (9 s) are lines
queued behind the lines of the same reply.

The cost (join review, corrected in the fix round): when Kokoro is slower than real time, clip 2 takes longer to
make than clip 1 takes to play, so a long line has a silent wait in the middle, at a sentence end; one file a line
never does (it waits at the start instead). The whole line also ends a little later (one synthesis call per clip).
Nothing of this was measured under load: both runs went at 4.4x to 5.1x real time (load average about 3). A clip
that is not there after the screen's 20 s wait, or is lost, is left out, and the line ends after the clips it
had (`clips.js`; before the fix round a last clip lost after the one before had ended hung the line until the
timeline's 60 s limit).

Seams: a clip's own edges keep only a little silence (the review's clips: tails 0.075-0.094 s, leads 0.025-0.033 s,
so about 0.1 s between two sentences), where inside one file a pause is about 0.36 s (median of 61 pauses of 0.15 s
or more in the one-file lines of `recordings/join/voice-before/`). The screen now starts each later clip SEAM =
0.25 s after the one before ends (`web/js/play/clips.js`), so two sentences meet with about 0.35 s between them,
as in one file. The edges start and end near zero, so no click.

## The engine the host chose, and ElevenLabs (settings, 2026-11-15)

The host chooses the engine in Settings > Voices (SPEC 5b): Kokoro (free, on this Mac), ElevenLabs (paid, needs a
key) or Off. `game/settings.py` keeps the choice in `<data>/settings.json`; `game/voice/chosen.py` `ChosenEngine` is
the speaker's engine and asks the store at each line, so a change holds from the next line.

- **One engine a line.** The speaker asks `ChosenEngine.current()` once a line and uses that engine for all of it: the
  spec (the voice's catalogue entry named by the engine's `voice_key`: `kokoro` or `elevenlabs`), the kept clip and
  the sound. A `_Line` now carries the whole catalogue entry, not the Kokoro spec. A voice with nothing for the engine
  fails and plays as text; there is still no fallback between engines.
- **Kept clips are kept by engine** (`key_of` holds the engine's name), so a Kokoro clip is never played on
  ElevenLabs (`tests/voice/test_voice_chosen.py`). The kept folder is now always given; the silent engine keeps
  nothing (`keeps = False`). Only Kokoro makes the fixed lines ahead (`prepares`): ElevenLabs costs money, so its
  fixed lines are made when a game speaks them, and then kept.
- **Kokoro is made once** and kept for a switch back (its model loads once); ElevenLabs is made again when its key or
  model changes. The engine chosen at start is made at start, so Kokoro's missing files still stop the server.
- **ElevenLabs** (`game/voice/elevenlabs.py`, ported from the old `dm/voices/elevenlabs.py`): POST
  `https://api.elevenlabs.io/v1/text-to-speech/<id>?output_format=pcm_24000`, header `xi-api-key`, body `{text,
  model_id, voice_settings: {speed}}`; the answer is raw PCM16 24 kHz mono, the frames every engine returns (an odd
  last byte is dropped). The mood leads the text as direction tags (`"nervous, quick"` -> `[nervous] [quick] ...`, at
  most three words), our sound tags become its audio tags (`<laughs>` -> `[laughs]`, `<short pause>` -> `[pause]`).
  Model `eleven_v4_turbo` (0.5 credit a character, the old game's choice for characters); the host may type another.
  A line with no words is silence without a call.
- **The voices** (`content/catalog/voices.json`): every voice has an `elevenlabs` entry `{id, name, speed?}` beside its
  Kokoro voice. 24 ids are the old game's castings of these very people (`data/castings.json` there; the narrator is
  the old house narrator Eldrin at speed 0.9); folio, kobold, sister-marigold-sunbeam, rue-cinderwhistle and
  pyrrick-kettlescale were picked from the old game's cached ElevenLabs library by kind (Tarquin, posh English;
  Minnie, high cartoon; Laurel, warm and kind; Vivien, mysterious witch; K. V. Hagen, deep and warm).
  `game/content/check_voices_eleven.py` (called from `check_voices.problems`) checks at load: an entry for every
  voice, an id of 20 letters and digits, a speed in 0.7 to 1.2, and no two speakers heard in one zone with one
  ElevenLabs voice. Only two ids were heard for real (narrator, nib); the other 27 are unproven until played.
- **Real calls** (docs/spend.md, about $0.01): the narrator's line of 45 characters came back as 3.36 s of speech in
  1.85 s, nib's 31 characters with mood "nervous, quick" as 2.4 s in 0.91 s; Parakeet heard both word for word
  ("The table is ready and the story is waiting.", "Pies are company property, sir.") and no mood tag was spoken.
- **VOICE=off holds for the run** over the file (a playthrough never spends on ElevenLabs); `VOICE=kokoro` is only the
  first-run default, so `make play` keeps the host's choice. `VOICE` from the environment still takes only kokoro or
  off (`game/config.py`, `tests/server/test_config.py`); ElevenLabs is chosen in the settings.
- **Test** in the Voices tab (`game/settings_api.py`) voices "The table is ready, and the story is waiting." in the
  narrator's voice on that engine into memory and answers `{"ok": true, "seconds"}` or `{"ok": false, "why"}`.

## Fixes after review (2026-11-15)

- **One line, one engine.** The engine is chosen when a line's first clip is voiced and kept on every clip of that
  line (`_Line.chosen`, shared by the clips), so a switch while a long line is voiced clip by clip holds from the next
  line, never in the middle of one. It is still chosen in the voice thread, not when the line is submitted: lines
  queued before a switch and not yet started are voiced on the new engine.
- **Kept clips know the ElevenLabs model.** `kept.engine_tag(engine)` is the engine part of a kept clip's key:
  `ElevenLabsEngine.kept_as` is `elevenlabs` for the default model (so the clips paid for before stay found) and
  `elevenlabs:<model>` for any other. Kokoro keys are unchanged.
- **One settings Test at a time** (`game/settings_api.py`): a second Test while one runs answers
  `{"ok": false, "why": "A test is already running."}` with no call. The page's button is the settings-page
  builder's (`web/js/ui/settings/service.js`).
