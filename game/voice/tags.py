"""The sound tags a spoken line may carry (<laugh>, <sigh>, <whispers>, <short pause>...) and the cleanups around
them. Each engine turns the kept tags into its own sounds; Kokoro drops all but the pauses (game/voice/kokoro.py).
Ported from the old dm/voices/tags.py. Depends on nothing else in game."""

import re

ALLOWED_TAGS = frozenset(
    {"whispers", "whispering", "laugh", "laughs", "sigh", "sighs", "gasp", "short pause", "long pause"}
)
ANY_TAG = re.compile(r"<([^<>]{1,60})>")
PAUSE = re.compile(r"<\s*(short|long) pause\s*>", re.I)
PAUSE_SECONDS = {"short": 0.4, "long": 0.9}  # the silence each pause tag becomes

_LEAD_PAUSE = re.compile(r"^\s*<\s*(short|long) pause\s*>", re.I)
_TRAIL_PAUSE = re.compile(r"<\s*(short|long) pause\s*>\s*$", re.I)
_WHISPER_TAG = re.compile(r"<\s*whisper(s|ing)?\s*>", re.I)
_WHISPER_STYLE = re.compile(r"\b(hushed|whisper\w*|murmur\w*|breathy)\b", re.I)
_SPACES = re.compile(r"\s{2,}")


def _squeeze(text: str) -> str:
    return _SPACES.sub(" ", text).strip()


def clean(text: str) -> str:
    """Keep the sound tags speech understands; drop stage directions like <quiets himself>. Then thin the pauses."""

    def keep_allowed(m: re.Match) -> str:
        return m.group(0) if m.group(1).strip().lower() in ALLOWED_TAGS else ""

    return thin_pauses(_squeeze(ANY_TAG.sub(keep_allowed, text or "")))


def thin_pauses(text: str) -> str:
    """One pause in a line at most, and none at its start or its end, where the gap between lines is pause enough.
    The old DM put one in nearly every line, and the owner found it annoying."""
    text = _strip_end_pauses(text)
    seen = []

    def first_only(m: re.Match) -> str:
        seen.append(m)
        return m.group(0) if len(seen) == 1 else ""

    return _squeeze(PAUSE.sub(first_only, text))


def _strip_end_pauses(text: str) -> str:
    while True:
        stripped = _LEAD_PAUSE.sub("", _TRAIL_PAUSE.sub("", text)).strip()
        if stripped == text.strip():
            return stripped
        text = stripped


def whispers(text: str) -> bool:
    """The line carries a whisper tag."""
    return bool(_WHISPER_TAG.search(text))


def unwhisper(style: str, text: str) -> tuple[str, str]:
    """Full voice: drop whisper tags from the text and whisper words from the style (hushed -> low)."""
    return _WHISPER_STYLE.sub("low", style or ""), _squeeze(_WHISPER_TAG.sub("", text))


def prepare(mood: str, text: str, *, may_whisper: bool) -> tuple[str, str]:
    """The mood and the text an engine gets: cleaned, and in full voice unless the line has a whisper tag and may
    whisper. A hushed mood without a whisper tag becomes low too (the old cap, kept: whispers were overdone)."""
    text = clean(text)
    if may_whisper and whispers(text):
        return mood or "", text
    return unwhisper(mood, text)


def spoken(text: str) -> str:
    """The words alone, every tag dropped."""
    return _squeeze(ANY_TAG.sub("", text))


def pause_seconds(text: str) -> float:
    """The seconds of silence the pause tags in a line add."""
    return sum(PAUSE_SECONDS[m.group(1).lower()] for m in PAUSE.finditer(text))
