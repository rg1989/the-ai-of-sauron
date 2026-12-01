"""The playthrough's report.md: what the slice promised and whether it happened, the seconds per DM answer, and
every step with what was sent, what came back and the checks (docs/integration.md section 8)."""

import statistics
import time

from tools.playthrough import checks

KOBOLDS = ("snikk", "fizzwick", "nubbin")


def _figures(beat: dict) -> dict:
    return {f["id"]: f for f in (beat.get("state") or {}).get("figures", [])}


def _between(beats: list[dict], scene: str) -> list[dict]:
    """The beats while a cutscene plays."""
    out, on = [], False
    for beat in beats:
        if beat["kind"] == "cutscene" and beat.get("id") == scene:
            on = bool(beat.get("on"))
        elif on:
            out.append(beat)
    return out


def promises(beats: list[dict], steps: list[dict]) -> list[tuple[str, bool]]:
    """(what the slice promises, whether these beats show it)."""
    cues = [b for b in beats if b["kind"] == "cue"]
    on = [b for b in beats if b["kind"] == "cutscene" and b.get("on")]
    sneeze = [b for b in _between(beats, "great-sneeze") if b["kind"] == "line" and b["by"] in ("professor", "folio")]
    turn = next((b for b in cues if b["cue"] == "turn" and b["state"].get("fight")), None)
    drop_after_hit = any(
        a.get("cue") == "hit" and a.get("who") == "nib" and b.get("cue") == "drop"
        for a, b in zip(beats, beats[1:], strict=False)
    )
    burst = next((b for b in cues if b["cue"] == "burst"), None)
    flee = next((b for b in cues if b["cue"] == "flee"), None)
    travel = next((b for b in cues if b["cue"] == "travel"), None)
    toll = [b for b in _between(beats, "toll-gate") if b["kind"] == "line" and b["by"] in KOBOLDS]
    wrong = [s for s in steps if s["what"].startswith("the other seat")]
    last = next((b for b in reversed(beats) if b.get("state")), {})
    return [
        (
            "the great sneeze plays with the Professor and Folio",
            any(b.get("id") == "great-sneeze" for b in on)
            and bool(sneeze)
            and all({"professor", "folio"} <= set(_figures(b)) for b in sneeze),
        ),
        (
            "the tower door opens",
            any("I15" in (b.get("state") or {}).get("map", {}).get("doors_open", []) for b in beats),
        ),
        ("the fight takes both heroes", bool(turn) and {"roman", "nina"} <= set(turn["state"]["fight"]["order"])),
        (
            "the wrong seat is refused with whose turn it is",
            bool(wrong) and wrong[0]["status"] == 409 and "turn" in str(wrong[0]["body"].get("error", "")),
        ),
        ("a hit on Nib drops a pie", drop_after_hit),
        ("a catch bursts a kobold into its page", bool(burst) and "kobold" in burst["state"]["pages"]),
        ("the last kobold flees to J24 (the well)", bool(flee) and flee["path"][-1] == [9, 23]),
        ("the fight ends", any(b.get("what") == "fight_over" for b in beats)),
        ("the whole party travels together", bool(travel) and {"roman", "nina", "folio"} <= set(travel["who"])),
        (
            "the toll-gate cutscene plays at the ladder",
            any(b.get("id") == "toll-gate" for b in on)
            and len(toll) >= 3
            and all({"roman", "nina", *KOBOLDS} <= set(_figures(b)) for b in toll[:3]),
        ),
        (
            "the toll kobolds walk back to their bridge",
            _walked_back(beats) or _figures(last).get("snikk", {}).get("cell") == [21, 19],
        ),
    ]


def _walked_back(beats: list[dict]) -> bool:
    """A walk cue after the toll-gate scene began that takes Snikk back to his bridge (V20): with the fog of war he
    walks out of the party's sight, so the last snapshot no longer lists him (play-2 finding 15)."""
    began = next((n for n, b in enumerate(beats) if b["kind"] == "cutscene" and b.get("id") == "toll-gate"), None)
    if began is None:
        return False
    for beat in beats[began:]:
        moves = beat.get("moves") or [] if beat.get("cue") == "walk" else []
        if any(m.get("who") == "snikk" and (m.get("path") or [None])[-1] == [21, 19] for m in moves):
            return True
    return False


def dm_seconds(steps: list[dict]) -> list[float]:
    out = []
    for step in steps:
        busy = {(b.get("state") or {}).get("floor", {}).get("busy") for b in step["beats"]}
        if "dm" in busy or "turn" in busy or "cutscene" in busy:
            out.append(step["seconds"])
    return out


def report_text(run) -> str:
    beats = run.host.beats
    out = [f"# Slice playthrough, {time.strftime('%Y-%m-%d %H:%M')}", ""]
    out += ["## The slice", ""]
    out += [f"- [{'x' if ok else ' '}] {what}" for what, ok in promises(beats, run.steps)]
    seconds = dm_seconds(run.steps)
    out += ["", "## Seconds per step with the DM", ""]
    if seconds:
        median = statistics.median(seconds)
        out.append(f"{len(seconds)} steps: median {median:.1f} s, min {min(seconds):.1f} s, max {max(seconds):.1f} s.")
    problems = checks.all_checks(run.host.beats, run.guest.beats)
    out += ["", "## Checks (section 8)", ""]
    out += [f"- {p}" for p in problems] or [
        "- all held: same v and current on both screens, every speaker on the " "board, no fight outside a fight"
    ]
    if run.notes:
        out += ["", "## Notes", ""] + [f"- {n}" for n in run.notes if n]
    out += ["", "## Steps", ""]
    for n, step in enumerate(run.steps, start=1):
        out.append(f"### {n}. {step['what']} ({step['who']})")
        out.append("")
        answer = step["body"].get("error") or "ok"
        out.append(
            f"Sent `{step['sent']}`: {step['status']} {answer}; {step['seconds']} s; floor open: {step['opened']}."
        )
        out.append("")
        shown = [checks.one_line(b) for b in step["beats"]]
        out += [f"    {line}" for line in shown if line]
        if step["problems"]:
            out += ["", *[f"- PROBLEM: {p}" for p in step["problems"]]]
        out.append("")
    return "\n".join(out) + "\n"


def marks(moments: dict[str, list[dict]]) -> list[str]:
    """For each screen: how many lines of a figure (not the narrator) had its speaking plate up and its name in
    the subtitle as the line began; the lines that did not."""
    out = []
    for who, seen in moments.items():
        lines = [m for m in seen if m["kind"] == "line" and m["by"] != "narrator"]
        good = [m for m in lines if m["speaking"] and m["speaking"].lower() in m["subtitle"].lower()]
        out.append(f"- {who}: {len(good)} of {len(lines)} spoken lines marked the speaker on the board")
        out += [f"  - not marked: [{m['seq']}] {m['by']}: {m['subtitle'][:60]}" for m in lines if m not in good]
    return out
