"""Watch the voices of a running game (VOICE=kokoro): every line beat's clips (or its one WAV) are fetched the moment
the beat comes, as a screen does, and timed. Writes voices.md: per line the seconds to the first sound (the first
clip answered), to the whole line (every clip), the clips, the beat's "ms" against the clips' real length, and a
summary.

    uv run python -m tools.playthrough.voice_watch --port 8800 --out recordings/fix-0/g --seconds 1200

It joins as a watcher (no seat), so the floor never waits for it. Stdlib only.
"""

import argparse
import struct
import threading
import time
import urllib.request
from pathlib import Path

from tools.playthrough.bot import Bot

LINE_WAIT = 20.0  # seconds a screen waits for a line's voice to start (web/js/play/timing.js VOICE_START_MS)


def wav_ms(data: bytes) -> int | None:
    """The length of a PCM WAV in milliseconds (from its header), or None."""
    if len(data) < 44 or data[:4] != b"RIFF":
        return None
    (rate,) = struct.unpack("<I", data[24:28])
    (bits,) = struct.unpack("<H", data[34:36])
    (channels,) = struct.unpack("<H", data[22:24])
    size = len(data) - 44
    return round(size * 1000 / (rate * channels * bits // 8))


class Watch:
    def __init__(self, port: int):
        self.port = port
        self.rows: list[dict] = []
        self.lock = threading.Lock()
        self.bot = Bot(port, guest=True, client="voice-watch", on_beat=self.beat)

    def beat(self, _bot, beat: dict) -> None:
        if beat.get("kind") == "line" and beat.get("audio"):
            threading.Thread(target=self.fetch, args=(beat, time.monotonic()), daemon=True).start()

    def fetch(self, beat: dict, came: float) -> None:
        clips = beat.get("clips") or [beat["audio"]]
        row = {
            "seq": beat["seq"],
            "by": beat.get("name") or beat.get("by"),
            "ms": beat.get("ms"),
            "chars": len(beat.get("text", "")),
            "clips": len(clips),
        }
        lengths = []
        try:
            for n, url in enumerate(clips):
                lengths.append(wav_ms(self.get(url)))
                if n == 0:
                    row["first_s"] = round(time.monotonic() - came, 2)
            row["wav_ms"] = sum(x or 0 for x in lengths)
        except Exception as err:  # noqa: BLE001 - a missing voice is a row of its own
            row["error"] = str(err)[:80]
        row["wait_s"] = round(time.monotonic() - came, 2)
        with self.lock:
            self.rows.append(row)

    def get(self, url: str) -> bytes:
        request = urllib.request.Request(f"http://127.0.0.1:{self.port}{url}", headers=self.bot.headers)
        with urllib.request.urlopen(request, timeout=LINE_WAIT + 5) as answer:
            return answer.read()


def report(rows: list[dict]) -> str:
    rows = sorted(rows, key=lambda r: r["seq"])
    lines = [
        "# Voices",
        "",
        "| seq | by | chars | clips | beat ms | wav ms | off | first sound after | whole line after |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        off = f"{(r['wav_ms'] - r['ms']) / max(1, r['ms']):+.0%}" if r.get("wav_ms") and r.get("ms") else "-"
        wav = r.get("wav_ms", r.get("error", "-"))
        first = f"{r['first_s']} s" if "first_s" in r else "-"
        lines.append(
            f"| {r['seq']} | {r['by']} | {r['chars']} | {r['clips']} | {r['ms']} | {wav} | {off} | {first} | "
            f"{r['wait_s']} s |"
        )
    lines += ["", summary(rows)]
    return "\n".join(lines) + "\n"


def median(values: list[float]) -> float:
    ordered = sorted(values)
    return ordered[len(ordered) // 2] if ordered else 0.0


def summary(rows: list[dict]) -> str:
    made = [r for r in rows if r.get("wav_ms")]
    if not made:
        return "No line was voiced."
    late = [r for r in rows if r["wait_s"] > LINE_WAIT or not r.get("wav_ms")]
    firsts = [r["first_s"] for r in made]
    long = [r["first_s"] for r in made if r["chars"] >= 100]
    offs = [abs(r["wav_ms"] - r["ms"]) / max(1, r["ms"]) for r in made]
    return (
        f"{len(made)} of {len(rows)} lines voiced; first sound after {min(firsts)}-{max(firsts)} s (median "
        f"{median(firsts)} s; lines of 100 characters or more: median {median(long)} s over {len(long)}); whole "
        f"lines median {median([r['wait_s'] for r in made])} s; beat ms off the real length by "
        f"{sum(offs) / len(offs):.0%} on average (worst {max(offs):.0%}); {len(late)} later than {LINE_WAIT:.0f} s "
        "or missing."
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tools.playthrough.voice_watch")
    parser.add_argument("--port", type=int, default=8800)
    parser.add_argument("--out", required=True)
    parser.add_argument("--seconds", type=float, default=1200)
    args = parser.parse_args(argv)
    watch = Watch(args.port)
    watch.bot.start()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + args.seconds
    try:
        while time.monotonic() < deadline:
            time.sleep(5)
            with watch.lock:
                (out / "voices.md").write_text(report(list(watch.rows)), encoding="utf-8")
    finally:
        watch.bot.stop()
    print(f"voices: {out / 'voices.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
