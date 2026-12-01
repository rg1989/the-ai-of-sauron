"""Publishing: the stagehand's events become numbered beats (docs/contracts.md section 3), voiced and sent.

Called by the table under its lock. Each event gets the next seq (game/table/beats.py); an event that changed the
board gets a new v and its snapshot, re-stamped with that v, that seq and the floor of the moment. A line carries
the state it is spoken in (the last snapshot before it), so every screen and every check can see who stands there.
A line by the narrator or a figure is given to the Speaker at once, as sentence clips: the beat carries "audio"
("/audio/<rel>", the first clip), "clips" (every clip's URL, in order) and "ms" (the estimate: the clips' sum).
A hero's own line is its player's words: no audio.
"""

from game.voice import tags
from game.voice.clips import split
from game.voice.speaker import NARRATOR

ROLL_MS = 1600  # how long a screen shows a roll card
TITLE_MS = 2500  # a cutscene's title card


def beats_of(table, events: list[dict], before: dict) -> list[dict]:
    """The beats of these events, in order. `before` is the snapshot the first line is spoken in."""
    last = before
    out = []
    for event in events:
        beat = _beat(table, event, last)
        if "state" in event:
            last = beat["state"]
        out.append(beat)
    return out


def _beat(table, event: dict, last: dict) -> dict:
    fields = {k: v for k, v in event.items() if k not in ("kind", "state")}
    kind = event["kind"]
    state = event.get("state")
    if state is not None:
        table.game.v += 1
    if kind == "line":
        fields["text"] = tags.clean(fields.get("text", ""))
    beat = table.beats.make(kind, **fields)
    if state is not None:
        beat["state"] = _stamped(table, state, beat)
    elif kind == "line":
        beat["state"] = _stamped(table, last, beat)
    if kind == "line":
        _voice(table, beat)
    return beat


def _stamped(table, state: dict, beat: dict) -> dict:
    shown = dict(state)
    shown["v"] = beat["v"]
    shown["seq"] = beat["seq"]
    shown["floor"] = table.floor.view()
    return shown


def voice_of(table, by: str) -> str | None:
    """The voice id of a speaker: the world's narrator, a figure's own voice; None for a hero (its player)."""
    if by == NARRATOR:
        return (table.content.world.get("narrator") or {}).get("voice") or NARRATOR
    fig = table.game.figures.get(by)
    if fig is None or fig.side == "hero":
        return None
    return fig.voice or None


def _voice(table, beat: dict) -> None:
    """The line's voice as sentence clips (game/voice/clips.py): "clips" are their URLs in order, "audio" the first
    (a screen plays them back to back); "ms", the length the floor and the subtitles go by, is the sum."""
    voice = voice_of(table, beat["by"])
    text = beat["text"]
    rels = None
    if voice is not None and table.speaker is not None:
        rels = table.speaker.submit_clips(table.game.id, beat["seq"], voice, text, beat.get("mood", ""))
    beat["audio"] = f"/audio/{rels[0]}" if rels else None
    if rels:
        beat["clips"] = [f"/audio/{rel}" for rel in rels]
    beat["ms"] = _length(table.speaker, text, voice)


def _length(speaker, text: str, voice: str | None) -> int:
    if speaker is None:
        return 0
    return sum(speaker.estimate_ms(clip, voice) for clip in split(text)) or speaker.estimate_ms(text, voice)


def played_ms(beats: list[dict]) -> int:
    """How long these beats take to play on a screen: the lines' ms, a roll card each, a title card."""
    total = 0
    for beat in beats:
        if beat["kind"] == "line":
            total += int(beat.get("ms") or 0)
        elif beat["kind"] == "roll":
            total += ROLL_MS
        elif beat["kind"] == "cutscene" and beat.get("on"):
            total += TITLE_MS
    return total
