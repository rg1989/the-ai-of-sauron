"""The voice worker: one thread voices lines in the order they were submitted, into
<saves>/<game id>/audio/<seq>.wav (SPEC section 9), beside the game's save <saves>/<game id>.json. submit() answers
at once with the relative path "<game id>/<seq>.wav" (the beat carries it as /audio/<game id>/<seq>.wav); wait()
gives the WAV bytes once made. Each line logs how long it waited in the queue, how long it took to make and its
real length against the estimate the beat carried (docs/notes/fixes.md has the timings). A failed line logs one
error and plays as text;
it never blocks the lines behind it. Depends on game.voice.audio and game.voice.tags."""

import logging
import os
import queue
import re
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

from game.voice import tags
from game.voice.audio import to_wav, wav_ms
from game.voice.clips import split
from game.voice.kept import engine_tag, key_of

log = logging.getLogger("game.voice")

NARRATOR = "narrator"
WHISPER_GAP = 12  # a character whispers at most once in this many lines of a game; the narrator never does
CHARS_PER_SECOND = 16.5  # Kokoro at speed 1.0: 73 slice lines of 2026-11-14 (docs/notes/fixes.md G)
MIN_MS = 250  # the shortest line: what a line with nothing to say becomes
GAME_ID = re.compile(r"^[A-Za-z0-9_-]{1,80}$")
REL = re.compile(r"^([A-Za-z0-9_-]{1,80})/(\d{1,9}(?:-\d{1,2})?)\.wav$")  # "<game>/<seq>.wav", "<game>/<seq>-<n>.wav"
AUDIO_DIR = "audio"
ENGINE_KEYS = {"kokoro", "elevenlabs"}  # the engine voices a catalogue entry may have


MAX_LINES = 512  # cap in-memory _Line records; finished clips live on disk and load from there


@dataclass
class _Line:
    rel: str
    game: str
    text: str
    mood: str
    entry: dict  # the voice's catalogue entry: the engine voicing the line takes its own spec from it
    done: threading.Event = field(default_factory=threading.Event)
    started: bool = False
    dropped: bool = False
    ms: int | None = None
    voice: str = ""
    queued: float = field(default_factory=time.monotonic)
    chosen: dict = field(default_factory=dict)  # shared by the clips of one line: {"engine": the engine voicing it}


class Speaker:
    """Speaker(engine, voices, saves_root, kept=None, clips=True): voices is content/catalog/voices.json ({id:
    {"kokoro": spec, "elevenlabs": spec}}); the engine (or the one ChosenEngine.current() gives at each line) takes
    the spec named by its voice_key, keeps clips unless its `keeps` is False and makes fixed lines ahead only when
    its `prepares` is not False; saves_root is the saves folder (Config.saves); kept: the kept clips
    (game/voice/kept.py), or None; clips: a long line is voiced as sentence clips (submit_clips).
    prepare([(voice id, text, mood)]): lines to keep ready, made only while no line of a game waits."""

    def __init__(self, engine, voices: dict, saves_root: Path, kept=None, clips: bool = True):
        self._engine = engine
        self._clips = clips  # False: submit_clips voices a line as one file (VOICE_CLIPS=off, to measure against)
        self._kept = kept
        self._ready: list[tuple[str, str, str]] = []  # fixed lines to make while idle (prepare)
        self._voices = voices
        self._root = Path(saves_root)
        self._lines: dict[str, _Line] = {}
        self._whispered: dict[str, int] = {}  # game id -> seq of its last whisper
        self._live_waiting = 0
        self._lock = threading.Lock()
        self._queue: queue.Queue = queue.Queue()
        self._thread = threading.Thread(target=self._work, name="voice", daemon=True)
        self._thread.start()

    def submit(self, game_id: str, seq: int, voice_id: str, text: str, mood: str = "") -> str | None:
        """Queue a line as one file; answers at once with "<game id>/<seq>.wav", or None when the voice is not in
        the catalogue (the line then plays as text)."""
        rels = self._queue_line(game_id, seq, voice_id, text, mood, clipped=False)
        return rels[0] if rels else None

    def submit_clips(self, game_id: str, seq: int, voice_id: str, text: str, mood: str = "") -> list[str] | None:
        """Queue a line as its sentence clips (game/voice/clips.py), in order, so the first is ready soonest:
        ["<game id>/<seq>.wav", "<game id>/<seq>-1.wav", ...]; None when the voice is not in the catalogue."""
        return self._queue_line(game_id, seq, voice_id, text, mood, clipped=self._clips)

    def _queue_line(self, game_id, seq, voice_id, text, mood, clipped: bool) -> list[str] | None:
        _check_ids(game_id, seq)
        entry = self._voices.get(voice_id)
        if not isinstance(entry, dict) or not ENGINE_KEYS & set(entry):
            log.error("no voice %r in the catalogue: line %s/%s plays as text", voice_id, game_id, seq)
            return None
        with self._lock:
            mood, text = self._delivery(game_id, seq, voice_id, mood, text)
            parts = (split(text) if clipped else [text]) or [text]
            lines, chosen = [], {}
            for n, part in enumerate(parts):
                rel = f"{game_id}/{seq}.wav" if n == 0 else f"{game_id}/{seq}-{n}.wav"
                lines.append(_Line(rel, game_id, part, mood, entry, voice=voice_id, chosen=chosen))
                self._lines[rel] = lines[-1]
            self._live_waiting += len(lines)
            self._prune_lines()
        for line in lines:
            self._queue.put(line)
        return [line.rel for line in lines]

    def _prune_lines(self) -> None:
        if len(self._lines) <= MAX_LINES:
            return
        stale = [rel for rel, ln in self._lines.items() if ln.done.is_set()]
        for rel in stale[: max(0, len(self._lines) - MAX_LINES)]:
            self._lines.pop(rel, None)

    def wait(self, rel: str, timeout: float = 20.0) -> bytes | None:
        """The WAV bytes of a line once made; None after the timeout, or when the line failed or was dropped."""
        path = self._path(rel)
        if path is None:
            return None
        with self._lock:
            line = self._lines.get(rel)
        if line is not None and not line.done.wait(timeout):
            return None
        if line is not None and line.ms is None:
            return None
        return path.read_bytes() if path.exists() else None

    def ms(self, rel: str) -> int | None:
        """The real length of a made line in milliseconds; None until it is made, or when it failed."""
        path = self._path(rel)
        if path is None:
            return None
        with self._lock:
            line = self._lines.get(rel)
        if line is not None:
            return line.ms
        return wav_ms(path.read_bytes()) if path.exists() else None

    def estimate_ms(self, text: str, voice_id: str | None = None) -> int:
        """How long a line will play, before it is made: its spoken letters at the active engine's voice speed."""
        text = tags.clean(text)
        entry = self._voices.get(voice_id) or {}
        engine_key = getattr(self._now(), "voice_key", "kokoro")
        speed = float((entry.get(engine_key) or entry.get("kokoro") or {}).get("speed") or 1.0)
        seconds = len(tags.spoken(text)) / CHARS_PER_SECOND / speed + tags.pause_seconds(text)
        return max(MIN_MS, round(seconds * 1000))

    def drop(self, game_id: str) -> int:
        """Stop voicing the queued lines of a game (a skipped scene, a new game); the line in hand finishes.
        Answers how many were dropped. Lines submitted later are voiced again."""
        count = 0
        with self._lock:
            for line in self._lines.values():
                if line.game == game_id and not line.started and not line.dropped:
                    line.dropped = True
                    line.done.set()
                    count += 1
            self._live_waiting = max(0, self._live_waiting - count)
        if count:
            log.info("dropped %d queued lines of %s", count, game_id)
        return count

    def prepare(self, lines) -> None:
        """Lines a game will speak word for word (the act's fixed lines): made into kept clips while idle."""
        if self._kept is None:
            return
        with self._lock:
            self._ready += [(voice, tags.clean(text), mood) for voice, text, mood in lines]
        self._queue.put(_IDLE)

    def close(self, timeout: float = 30.0) -> None:
        """Voice what is queued, then stop the worker."""
        self._queue.put(None)
        self._thread.join(timeout)

    def _delivery(self, game_id: str, seq: int, voice_id: str, mood: str, text: str) -> tuple[str, str]:
        last = self._whispered.get(game_id)
        may_whisper = voice_id != NARRATOR and (last is None or seq - last >= WHISPER_GAP)
        mood, text = tags.prepare(mood, text, may_whisper=may_whisper)
        if may_whisper and tags.whispers(text):
            self._whispered[game_id] = seq
        return mood, text

    def _path(self, rel: str) -> Path | None:
        """Where the line "<game id>/<seq>.wav" lives on disk; None for anything else."""
        found = REL.match(rel or "")
        if found is None:
            return None
        game_id, name = found.groups()
        return self._root / game_id / AUDIO_DIR / f"{name}.wav"

    def _work(self) -> None:
        try:
            self._engine.warm()
        except Exception as err:  # noqa: BLE001 - the lines then fail one by one, each with its error
            log.error("the voice engine did not load: %s", err)
        while (line := self._queue.get()) is not None:
            if line is _IDLE:
                self._make_ready()
            elif self._take(line):
                self._voice(line)
                if self._ready and self._queue.empty():
                    self._queue.put(_IDLE)  # back to the fixed lines once the game's lines are made

    def _now(self):
        """The engine that voices the next line: the one chosen now (game/voice/chosen.py), or the only one."""
        current = getattr(self._engine, "current", None)
        return current() if callable(current) else self._engine

    def _keeps(self, engine) -> bool:
        return self._kept is not None and getattr(engine, "keeps", True)

    def _made(self, line: _Line) -> bytes:
        """The WAV of a line: its kept clip of this engine when there is one, else made (and kept). One engine
        makes the whole line, every clip of it: its spec, its kept clip and its sound."""
        if line.chosen.get("engine") is None:
            line.chosen["engine"] = self._now()  # chosen when the line's first clip is voiced, kept for the rest
        engine = line.chosen["engine"]
        voice_key = getattr(engine, "voice_key", "kokoro")
        spec = line.entry.get(voice_key)
        if not isinstance(spec, dict):
            raise ValueError(f"the voice {line.voice!r} has no {voice_key} voice in the catalogue")
        key = key_of(engine_tag(engine), spec, line.mood, line.text) if self._keeps(engine) else None
        kept = self._kept.get(key) if key else None
        if kept is not None:
            return kept
        wav = to_wav(engine.synth(line.text, line.mood, spec))
        if key:
            self._kept.put(key, wav)
        return wav

    def _make_ready(self) -> None:
        """One fixed line into a kept clip, then the queue again (a line of a game goes first); more while idle.
        Only an engine that prepares (Kokoro: free) makes them ahead; the lines wait for one that does."""
        engine = self._now()
        if not (self._keeps(engine) and getattr(engine, "prepares", True)):
            return
        with self._lock:
            item = self._ready.pop(0) if self._ready else None
        if item is None:
            return
        voice, text, mood = item
        mood, text = tags.prepare(mood, text, may_whisper=voice != NARRATOR)
        spec = self._voices.get(voice, {}).get(getattr(engine, "voice_key", "kokoro"))
        clips = (split(text) if self._clips else [text]) or [text]
        for idx, clip in enumerate(clips):  # kept as a game voices them (submit_clips)
            with self._lock:
                preempt = self._live_waiting > 0
                if preempt:
                    self._ready.insert(0, (voice, " ".join(clips[idx:]), mood))
            if preempt:
                self._queue.put(_IDLE)
                return
            self._keep(engine, spec, mood, clip)
        if self._ready and self._queue.empty():
            self._queue.put(_IDLE)

    def _keep(self, engine, spec: dict | None, mood: str, text: str) -> None:
        key = key_of(engine_tag(engine), spec or {}, mood, text)
        try:
            if spec and self._kept.get(key) is None:
                began = time.monotonic()
                self._kept.put(key, to_wav(engine.synth(text, mood, spec)))
                log.info(
                    "kept clip made in %.1f s (%d to go): %s", time.monotonic() - began, len(self._ready), text[:40]
                )
        except Exception as err:  # noqa: BLE001 - a fixed line that fails is made again in its game
            log.error("the kept clip of %r failed: %s", text[:40], err)

    def _take(self, line: _Line) -> bool:
        with self._lock:
            if line.dropped:
                return False
            line.started = True
            self._live_waiting = max(0, self._live_waiting - 1)
            return True

    def _voice(self, line: _Line) -> None:
        began = time.monotonic()
        try:
            wav = self._made(line)
            _write(self._path(line.rel), wav)
            line.ms = wav_ms(wav)
            log.info(
                "voice %s: queued %.2f s, made in %.2f s, %d ms long (estimate %d ms), %d waiting",
                line.rel,
                began - line.queued,
                time.monotonic() - began,
                line.ms,
                self.estimate_ms(line.text, line.voice),
                self._queue.qsize(),
            )
        except Exception as err:  # noqa: BLE001 - one failed line must never stop the queue
            log.error("voice %s failed, it plays as text: %s", line.rel, err)
        finally:
            line.done.set()


_IDLE = object()  # a mark in the queue: make a fixed line if nothing else waits


def _check_ids(game_id: str, seq: int) -> None:
    if not isinstance(game_id, str) or not GAME_ID.match(game_id):
        raise ValueError(f"unsafe game id {game_id!r}")
    if not isinstance(seq, int) or isinstance(seq, bool) or seq < 0:
        raise ValueError(f"bad seq {seq!r}")


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part")
    part.write_bytes(data)
    os.replace(part, path)
