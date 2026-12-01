"""Kept clips: a voiced line is kept by what makes it (the engine, the voice spec, the mood and the words), so the
same line is never made twice (the old game's kept()). The act's fixed lines (the prologue, the opening, every
cutscene line) are the same in every game: the Speaker makes them while it has nothing else to do, and a new game
plays them at once. On this Mac under load Kokoro made speech at 0.4x real time (docs/notes/fixes.md G): the
fixed lines of the slice's opening took 2 minutes to voice before.

    Kept(root)                          root: a folder (data/voice-cache; tests: tmp_path)
    kept.get(key) -> WAV bytes | None   kept.put(key, wav)
    key_of(engine, spec, mood, text) -> str
    engine_tag(engine) -> str           the engine part of a key: its kept_as (ElevenLabs: the name and a model
                                        other than the default), else its name
    fixed_lines(content) -> [(voice id, text, mood)]   the act's lines whose words never change
"""

import hashlib
import json
import os
import threading
from pathlib import Path

MAX_BYTES = 500 * 1024 * 1024  # 500 MB cap on data/voice-cache; oldest clips evicted first


def engine_tag(engine) -> str:
    """What a clip is kept under for this engine: two models of one engine never share a clip."""
    return getattr(engine, "kept_as", "") or getattr(engine, "name", "")


def key_of(engine: str, spec: dict, mood: str, text: str) -> str:
    raw = json.dumps([engine, spec, mood, text], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


class Kept:
    def __init__(self, root, max_bytes: int = MAX_BYTES):
        self.root = Path(root)
        self._max_bytes = max_bytes
        self._puts = 0

    def _path(self, key: str) -> Path:
        return self.root / key[:2] / f"{key}.wav"

    def get(self, key: str) -> bytes | None:
        path = self._path(key)
        if not path.exists():
            return None
        try:
            os.utime(path, None)  # refresh mtime for LRU eviction
        except OSError:
            pass
        return path.read_bytes()

    def put(self, key: str, wav: bytes) -> None:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.part")
        part.write_bytes(wav)
        os.replace(part, path)
        self._puts += 1
        if self._max_bytes > 0 and (self._puts == 1 or self._puts % 32 == 0):
            self._trim()

    def _trim(self) -> None:
        files = []
        total = 0
        for p in self.root.rglob("*.wav"):
            try:
                st = p.stat()
            except OSError:
                continue
            files.append((st.st_mtime, st.st_size, p))
            total += st.st_size
        if total <= self._max_bytes:
            return
        files.sort()
        for _, size, p in files:
            if total <= self._max_bytes:
                break
            try:
                p.unlink()
                total -= size
            except OSError:
                pass


def fixed_lines(content) -> list[tuple[str, str, str]]:
    """The narrator's prologue and opening, then every cutscene line by its speaker's voice."""
    narrator = (content.world.get("narrator") or {}).get("voice") or "narrator"
    act = content.act
    lines = [(narrator, text, "") for text in (act.prologue, act.opening) if text]
    for scene in act.cutscenes:
        for line in scene.lines:
            person = act.people.get(line["by"])
            voice = person.voice if person is not None else None
            if voice:
                lines.append((voice, line["text"], line.get("mood", "")))
    return lines
