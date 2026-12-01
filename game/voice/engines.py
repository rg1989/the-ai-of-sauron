"""Which speech engine speaks: Kokoro (free, on this Mac), ElevenLabs (paid) or silence (tests and "off"). Every engine
has the same two methods: warm() and synth(text, mood, spec) -> PCM16 24 kHz mono bytes, where spec is the voice's
entry for that engine in content/catalog/voices.json (engine.voice_key names the entry: "kokoro" or "elevenlabs").
There is no fallback between engines: a line an engine cannot make fails and plays as text. The engine the host
chose now is game/voice/chosen.py ChosenEngine. Depends on game.voice.audio, kokoro and elevenlabs."""

from pathlib import Path
from typing import Protocol

from game.voice.audio import silence
from game.voice.elevenlabs import MODEL as ELEVEN_MODEL
from game.voice.elevenlabs import ElevenLabsEngine
from game.voice.kokoro import MODEL_FILE, VOICES_FILE, KokoroEngine

SILENT_SECONDS = 0.25


class Engine(Protocol):
    name: str

    def warm(self) -> None: ...

    def synth(self, text: str, mood: str, spec: dict) -> bytes: ...


class SilentEngine:
    """A quarter second of silence for every line: for tests and for playing without voices (off)."""

    name = "silent"
    voice_key = "kokoro"  # any voice of the catalogue will do
    keeps = False  # silence is not worth a file
    prepares = False

    def warm(self) -> None:
        return None

    def synth(self, text: str, mood: str, spec: dict) -> bytes:
        return silence(SILENT_SECONDS)


def make_engine(name: str, kokoro_dir: Path, key: str = "", model: str = ELEVEN_MODEL) -> Engine:
    """The engine called `name` ("kokoro", "elevenlabs", or "off"/"silent"). Kokoro's files must be in kokoro_dir:
    a missing file is an error now, not a silent game later. ElevenLabs takes its key and model."""
    if name in ("off", "silent"):
        return SilentEngine()
    if name == "kokoro":
        engine = KokoroEngine(Path(kokoro_dir) / MODEL_FILE, Path(kokoro_dir) / VOICES_FILE)
        problems = engine.problems()
        if problems:
            raise FileNotFoundError("; ".join(problems))
        return engine
    if name == "elevenlabs":
        return ElevenLabsEngine(key=key, model=model)
    raise ValueError(f"unknown voice engine {name!r} (kokoro, elevenlabs, off)")


def kokoro_ready(kokoro_dir: Path) -> bool:
    """Kokoro's two files are where make_engine looks for them."""
    return (Path(kokoro_dir) / MODEL_FILE).is_file() and (Path(kokoro_dir) / VOICES_FILE).is_file()
