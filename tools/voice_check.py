"""Voice one short line per voice with the real Kokoro model, so the owner can audition them by ear and we know how
fast it is. Reads content/catalog/voices.json when it exists, else the slice table from the voice study. Writes
recordings/voices/<id>.wav and prints the time per line. Never plays sound.

Usage (from the repo root): uv run python -m tools.voice_check [--only nib gorp] [--out recordings/voices]"""

import argparse
import json
import time
from pathlib import Path

from game.content.check_voices import kokoro_ids, voice_problems
from game.voice.audio import pcm_ms, to_wav
from game.voice.kokoro import MODEL_FILE, VOICES_FILE, KokoroEngine

ROOT = Path(__file__).resolve().parent.parent
LINE = "I am {name}. A pie went missing at dawn, and nobody saw a thing."

# The slice cast from the voice study (section 6.7), used until content/catalog/voices.json exists.
SLICE = {
    "narrator": ("bm_george", "en-gb", 0.86),
    "folio": ("bm_fable", "en-gb", 0.93),
    "barnaby": ("bm_lewis", "en-gb", 0.9),
    "nib": ("bm_daniel", "en-gb", 1.08),
    "gorp": ("am_liam", "en-gb", 0.95),
    "snikk": ("am_puck", "en-gb", 1.1),
    "nubbin": ("am_eric", "en-us", 1.1),
    "roman": ("am_michael", "en-us", 1.0),
    "hollyhock": ("bf_emma", "en-gb", 1.05),
    "granny": ("bf_isabella", "en-gb", 0.9),
    "maple": ("bf_lily", "en-gb", 1.0),
    "fizzwick": ("bf_alice", "en-gb", 1.05),
    "gilda": ("af_kore", "en-gb", 0.95),
    "nina": ("af_heart", "en-us", 1.0),
}


def load_voices(catalog: Path) -> tuple[dict, str]:
    """The voices to audition and where they came from."""
    if catalog.exists():
        return json.loads(catalog.read_text()), str(catalog)
    table = {key: {"kokoro": {"voice": v, "lang": lang, "speed": speed}} for key, (v, lang, speed) in SLICE.items()}
    return table, "the slice table (no voices.json yet)"


def problems(voices: dict, voices_file: Path) -> list[str]:
    """The load check's verdict on each entry (game/content/check_voices.py): the one rule for a good voice."""
    known = kokoro_ids(voices_file)
    found = []
    for key, entry in voices.items():
        found += voice_problems(key, entry.get("kokoro", {}), known)
    return found


def voice_line(engine: KokoroEngine, voice_id: str, spec: dict, out: Path) -> dict:
    """Voice one line into out/<id>.wav; answers the numbers for the report."""
    text = LINE.format(name=voice_id.replace("-", " ").title())
    start = time.perf_counter()
    pcm = engine.synth(text, "", spec)
    made = time.perf_counter() - start
    (out / f"{voice_id}.wav").write_bytes(to_wav(pcm))
    speech = pcm_ms(pcm) / 1000
    return {
        "id": voice_id,
        "voice": spec["voice"],
        "speed": spec.get("speed", 1.0),
        "chars": len(text),
        "speech": speech,
        "made": made,
    }


def report(row: dict) -> str:
    realtime = row["speech"] / row["made"] if row["made"] else 0
    chars_per_s = row["chars"] / (row["speech"] * row["speed"]) if row["speech"] else 0  # speech scales as 1/speed
    return (
        f"{row['id']:<14} {row['voice']:<22} speed {row['speed']:<5} "
        f"{row['speech']:5.2f} s of speech made in {row['made']:5.2f} s ({realtime:4.1f}x), "
        f"{chars_per_s:4.1f} chars/s at speed 1"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--catalog", type=Path, default=ROOT / "content/catalog/voices.json")
    parser.add_argument("--kokoro", type=Path, default=ROOT / "data/kokoro", help="folder of the two model files")
    parser.add_argument("--out", type=Path, default=ROOT / "recordings/voices")
    parser.add_argument("--only", nargs="*", default=None, help="voice ids to voice (default: all)")
    args = parser.parse_args()
    voices, source = load_voices(args.catalog)
    engine = KokoroEngine(args.kokoro / MODEL_FILE, args.kokoro / VOICES_FILE)
    if engine.problems():
        raise SystemExit("\n".join(engine.problems()))
    faults = problems(voices, engine.voices_path)
    if faults:
        raise SystemExit("voices.json has problems:\n" + "\n".join(faults))
    args.out.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    engine.warm()
    print(f"voices from {source}; Kokoro loaded in {time.perf_counter() - start:.2f} s")
    rows = [voice_line(engine, key, entry["kokoro"], args.out) for key, entry in voices.items() if wanted(key, args)]
    for row in rows:
        print(report(row))
    summary(rows, args.out)


def wanted(voice_id: str, args: argparse.Namespace) -> bool:
    return args.only is None or voice_id in args.only


def summary(rows: list[dict], out: Path) -> None:
    if not rows:
        print("no voices matched")
        return
    speech = sum(r["speech"] for r in rows)
    made = sum(r["made"] for r in rows)
    chars = sum(r["chars"] for r in rows)
    at_speed_one = sum(r["speech"] * r["speed"] for r in rows)
    print(f"{len(rows)} lines: {speech:.1f} s of speech in {made:.1f} s ({speech / made:.1f}x realtime)")
    print(f"mean {made / len(rows):.2f} s per line; {chars / at_speed_one:.1f} chars of text per second at speed 1")
    print(f"files in {out}")


if __name__ == "__main__":
    main()
