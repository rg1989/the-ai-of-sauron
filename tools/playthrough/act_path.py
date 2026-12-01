"""Play a written path of act_drive commands, one after the other, against the running game (an act's shortest whole
path, docs/notes/final-playthrough.md). A path file holds one command a line, as act_drive takes it after the run
name (`say 2 "I go to the bar."`); blank lines and lines starting with # are skipped. The DM is a live model, so a path
is a guide, not a promise: the run stops at the first refused command or at a line `expect <quest> <state>` that does
not hold, and says where, so a person can take over with act_drive from there.

    tools/playthrough/server.sh <run>                                   (RUNS=recordings/final-play)
    uv run python -m tools.playthrough.act_path <run> tools/playthrough/the-invitation.path [--from N]
"""

import argparse
import json
import shlex
import sys
import time

from tools.playthrough import act_drive


def lines_of(path: str) -> list[str]:
    with open(path, encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip() and not line.lstrip().startswith("#")]


def quest_state(run: str, quest: str) -> str | None:
    state = json.loads((act_drive.RUNS / run / "last-state.json").read_text(encoding="utf-8"))
    return next((q["state"] for q in state.get("quests", []) if q["id"] == quest), None)


def last_step(run: str) -> dict:
    with open(act_drive.RUNS / run / "steps.jsonl", encoding="utf-8") as f:
        return json.loads(f.readlines()[-1])


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tools.playthrough.act_path")
    parser.add_argument("run")
    parser.add_argument("path")
    parser.add_argument("--from", dest="start", type=int, default=1, help="the first line to play (1-based)")
    args = parser.parse_args(argv)
    started = time.monotonic()
    for n, line in enumerate(lines_of(args.path), 1):
        if n < args.start:
            continue
        words = shlex.split(line)
        print(f"=== {n}: {line}", flush=True)
        if words[0] == "expect":
            seen = quest_state(args.run, words[1])
            if seen != words[2]:
                print(f"stopped at line {n}: {words[1]} is {seen}, not {words[2]}")
                return 1
            continue
        act_drive.main([args.run, *words])
        if words[0] not in act_drive.SCREEN_COMMANDS and last_step(args.run).get("status") not in (None, 200):
            print(f"stopped at line {n}: refused ({last_step(args.run).get('error')})")
            return 1
    print(f"path done in {round((time.monotonic() - started) / 60, 1)} min")
    return 0


if __name__ == "__main__":
    sys.exit(main())
