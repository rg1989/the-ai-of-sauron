"""Kokoro-82M: free voices made on this machine (kokoro-onnx on the CPU). The voice table, the moods a line's style
picks, pauses as real silence, and the lazy model loader. Which voice a character has is content
(content/catalog/voices.json), checked at load by game/content/check_voices.py, never cast at runtime. The engine
voices every voice that check passes: any voice of Kokoro's voices file, or a blend "a+b(+c...)" of them. The graded
table VOICES is the list to cast from, not a gate. Ported from the old dm/voices/kokoro.py.
Depends on game.voice.audio and game.voice.tags."""

import importlib.util
import re
import threading
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple

import numpy as np

from game.voice.audio import RATE, silence
from game.voice.tags import ANY_TAG, PAUSE_SECONDS

MODEL_FILE = "kokoro-v1.0.onnx"  # 325 MB, full precision
VOICES_FILE = "voices-v1.0.bin"  # 28 MB
THREADS = 4  # the M2's performance cores; more threads were slower there
SPEED_MIN, SPEED_MAX = 0.5, 2.0
BLEND = 0.3  # share of the mood donor's prosody; 0 turns it off. Tuned by ear (0.2-0.4).
HALF = 128  # a voice vector's first half is timbre, its second half prosody (pitch contour, energy, timing)
NOTHING_SECONDS = 0.25  # what a line with no words to say becomes


class Voice(NamedTuple):
    """One Kokoro voice: grade (Kokoro's VOICES.md, A=10 ... D=1, F=0), median pitch in Hz, age band, timbre."""

    grade: float
    hz: int
    band: str
    words: str


# The graded English voices to cast from. The prefix gives accent and gender: af/am American female/male, bf/bm
# British. am_adam (graded F+) and the 26 other-language voices of the voices file are left out of the table.
VOICES = {
    "af_heart": Voice(10, 197, "adult", "warm gentle kind soft earnest sweet storyteller"),
    "af_bella": Voice(9, 195, "young", "bright lively energetic passionate cheeky expressive"),
    "af_nicole": Voice(7, 160, "adult", "soft breathy whispering quiet calm silky intimate mysterious"),
    "af_aoede": Voice(5, 178, "adult", "smooth melodic breezy lilting charming"),
    "af_kore": Voice(5, 152, "adult", "firm confident clear commanding crisp steady"),
    "af_sarah": Voice(5, 188, "adult", "calm composed earnest steady knowing"),
    "af_alloy": Voice(4, 147, "adult", "cool level neutral dry cold"),
    "af_nova": Voice(4, 155, "young", "crisp bright quick clear inquisitive"),
    "af_sky": Voice(3, 155, "young", "airy light breezy young"),
    "af_jessica": Voice(1, 200, "young", "chirpy quick bright young rapid"),
    "af_river": Voice(1, 177, "adult", "relaxed gentle soft easy"),
    "am_michael": Voice(5, 115, "adult", "warm steady earnest friendly smooth storyteller"),
    "am_fenrir": Voice(5, 139, "adult", "rough gruff strong rasping intense defiant"),
    "am_puck": Voice(5, 110, "young", "playful sly mischievous quick cheeky sarcastic"),
    "am_echo": Voice(1, 108, "adult", "resonant smooth calm steady"),
    "am_eric": Voice(1, 156, "adult", "confident clipped crisp sharp"),
    "am_liam": Voice(1, 122, "young", "young casual friendly nasal"),
    "am_onyx": Voice(1, 87, "adult", "deep dark smooth rumbling hollow cold"),
    "am_santa": Voice(0.5, 172, "old", "jolly hearty warm merry"),
    "bf_emma": Voice(7, 183, "adult", "refined warm elegant calm silky storyteller"),
    "bf_isabella": Voice(4, 203, "adult", "crisp poised clipped sharp aristocratic commanding"),
    "bf_alice": Voice(1, 214, "young", "gentle soft sweet young"),
    "bf_lily": Voice(1, 194, "young", "soft light young gentle bright"),
    "bm_fable": Voice(4, 117, "adult", "storyteller expressive dramatic warm resonant"),
    "bm_george": Voice(4, 142, "old", "distinguished mature authoritative dry aristocratic clipped regal"),
    "bm_lewis": Voice(2, 86, "old", "deep gravelly gruff rumbling weathered growling"),
    "bm_daniel": Voice(1, 122, "adult", "calm measured gentle soft steady"),
}


class Mood(NamedTuple):
    """Kokoro takes no acting directions, so a style word picks a mood: a pace, a sentence-end mark and a prosody
    donor (female, male) of the speaker's gender, so the pitch stays and only the delivery is lent."""

    words: re.Pattern
    pace: float
    mark: str | None
    donors: tuple[str, str]


def _mood(words: str, pace: float, mark: str | None, female: str, male: str) -> Mood:
    return Mood(re.compile(words, re.I), pace, mark, (female, male))


# The first row that matches wins, strongest first.
MOODS = (
    _mood(r"shout|roar|yell|scream|bellow|frantic|panic|furious|rage|enraged", 1.18, "!", "af_bella", "am_fenrir"),
    _mood(r"hush|whisper|dread|menac|ominous|sinister|secret|murmur", 0.85, "…", "af_nicole", "am_onyx"),
    _mood(
        r"urgent|hurried|rapid|fast|quick|excited|breathless|eager|alarm|terrif|scared|afraid|fear",
        1.12,
        None,
        "af_bella",
        "am_puck",
    ),
    _mood(r"angry|fierce|defiant|harsh|threat|snarl|stern|icy", 1.0, None, "af_kore", "am_fenrir"),
    _mood(
        r"sad|mournful|grief|weary|tired|somber|sombre|solemn|grave|tearful|wistful|sigh|slow",
        0.88,
        None,
        "af_sarah",
        "bm_daniel",
    ),
    _mood(r"cheer|joy|merry|laugh|amused|playful|mischiev|delight|teasing|gleeful", 1.05, None, "af_bella", "am_puck"),
)
_PAUSE_SPLIT = re.compile(r"<\s*(short|long) pause\s*>", re.I)
_HAS_WORDS = re.compile(r"[A-Za-z0-9]")


def mood_for(style: str, text: str = "") -> Mood | None:
    """The mood row for a line: from its style, else from its sound tags (<whispers>, <laugh>, <sigh>)."""
    for words in (style or "", " ".join(ANY_TAG.findall(text))):
        for mood in MOODS:
            if mood.words.search(words):
                return mood
    return None


def speakable(text: str, mark: str | None) -> str:
    """The words Kokoro reads: tags dropped; a shout ends its sentences on '!', a hush trails its clauses '…'."""
    words = re.sub(r"\s{2,}", " ", ANY_TAG.sub("", text)).strip()
    if mark == "!":
        return re.sub(r"(?<![.!?])\.(?=\s|$)", "!", words)
    if mark == "…":
        return re.sub(r"\s*[,;](?=\s)", "…", words)
    return words


def split_pauses(text: str) -> list[tuple[str, float]]:
    """The line cut at its pause tags: (text, seconds of silence after it) for each piece."""
    bits = _PAUSE_SPLIT.split(text)  # text, short|long, text, short|long, ..., text
    pieces = []
    for i in range(0, len(bits), 2):
        pause = PAUSE_SECONDS[bits[i + 1].lower()] if i + 1 < len(bits) else 0.0
        pieces.append((bits[i], pause))
    return pieces


def bases(voice: str) -> list[str]:
    """The voices a spec's voice is made of: "a", or each part of a blend "a + b + c". Splits exactly as
    game/content/check_voices.bases does (tests/voice/test_voice_agreement.py holds them together)."""
    return [part.strip() for part in voice.split("+") if part.strip()] or [voice]


def load_model(model_path: Path, voices_path: Path):
    """The real kokoro_onnx model on the CPU with THREADS intra-op threads (about 1 s)."""
    import onnxruntime as rt
    from kokoro_onnx import Kokoro

    opts = rt.SessionOptions()
    opts.intra_op_num_threads = THREADS
    session = rt.InferenceSession(str(model_path), sess_options=opts, providers=["CPUExecutionProvider"])
    return Kokoro.from_session(session, str(voices_path))


class KokoroEngine:
    """Speech from Kokoro. synth(text, mood, spec) -> PCM16 24 kHz mono. The model loads once, on first use."""

    name = "kokoro"

    def __init__(self, model_path: Path, voices_path: Path, *, loader: Callable = load_model, blend: float = BLEND):
        self.model_path = Path(model_path)
        self.voices_path = Path(voices_path)
        self._loader = loader
        self._blend = blend
        self._model = None
        self._load_lock = threading.Lock()
        self._run_lock = threading.Lock()

    def problems(self) -> list[str]:
        """Why this engine cannot speak here (empty when it can)."""
        found = []
        if not self.model_path.exists():
            found.append(f"Kokoro model file missing: {self.model_path}")
        if not self.voices_path.exists():
            found.append(f"Kokoro voices file missing: {self.voices_path}")
        if importlib.util.find_spec("kokoro_onnx") is None:
            found.append("the kokoro-onnx package is not installed")
        return found

    def warm(self) -> None:
        """Load the model now, so the first line is not slow."""
        self._loaded()

    def _loaded(self):
        with self._load_lock:
            if self._model is None:
                self._model = self._loader(self.model_path, self.voices_path)
            return self._model

    def synth(self, text: str, mood: str, spec: dict) -> bytes:
        """One line as PCM16. The mood sets the pace, the punctuation and a share of a donor's prosody;
        <short pause>/<long pause> become silence; other sound tags drop."""
        model = self._loaded()
        parts = bases(spec.get("voice") or "")
        missing = [part for part in parts if part not in model.voices]
        if missing:
            raise ValueError(f"Kokoro has no voice {missing[0]!r}")
        row = mood_for(mood, text)
        pace, mark = (row.pace, row.mark) if row else (1.0, None)
        speed = max(SPEED_MIN, min(SPEED_MAX, float(spec.get("speed") or 1.0) * pace))
        pieces = [(speakable(words, mark), pause) for words, pause in split_pauses(text)]
        if not any(_HAS_WORDS.search(words) for words, _ in pieces):
            return silence(NOTHING_SECONDS)
        style = self._style(model, parts, row.donors if row else None)
        with self._run_lock:  # one line at a time: the first sentence of a reply comes back soonest
            chunks = self._render(model, pieces, style, speed, spec.get("lang") or "en-us")
        return (np.clip(np.concatenate(chunks), -1.0, 1.0) * 32767).astype("<i2").tobytes()

    def _style(self, model, parts: list[str], donors: tuple[str, str] | None) -> np.ndarray:
        """The voice vector: one voice, or the mean of a blend's parts; a mood lends a share of a donor's prosody
        of the first part's gender (the second letter of a Kokoro id: f or m)."""
        vector = np.mean([model.voices[part] for part in parts], axis=0)
        if not donors or not self._blend:
            return vector
        donor = model.voices[donors[1] if parts[0][1:2] == "m" else donors[0]]
        prosody = (1 - self._blend) * vector[..., HALF:] + self._blend * donor[..., HALF:]
        return np.concatenate([vector[..., :HALF], prosody], -1)

    def _render(self, model, pieces, style, speed: float, lang: str) -> list[np.ndarray]:
        chunks = []
        for words, pause in pieces:
            if _HAS_WORDS.search(words):
                speech, rate = model.create(words, style, speed=speed, lang=lang)
                if rate != RATE:
                    raise ValueError(f"unexpected Kokoro sample rate {rate}")
                chunks.append(np.asarray(speech, dtype=np.float32))
            if pause:  # a leading one too: a line can start with the pause between sentences
                chunks.append(np.zeros(int(pause * RATE), dtype=np.float32))
        return chunks
