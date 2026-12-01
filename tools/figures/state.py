"""A figure's state file, art/kit/raw/<world>/<id>.state.json, in the format of the lead's tripo_figure.py, so the
tool takes over a figure that script began and never pays twice for a step:

    {"start_balance": 1390.0, "token": "file_...",
     "model": {"task_id", "before", "expected", "done", "output", "credits", "after"},
     "rig-check": {...}, "rig": {...}, "clips": {...}}

A step with a task_id and no `done` was sent and not finished: it is waited for, never sent again. The tool adds
keys the script never reads: `failed` and `yes` in a step, `tries` (failed tries set aside by --again), `paint`.

    load(path) -> dict          {} when there is none
    save(path, state)           written whole, then moved into place
"""

import json
from pathlib import Path


def load(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text())


def save(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_text(json.dumps(state, indent=1))
    part.replace(path)


def step_status(state: dict, key: str) -> str:
    """done, failed, sent (not finished) or todo."""
    record = state.get(key)
    if not record:
        return "todo"
    if record.get("done"):
        return "done"
    if record.get("failed"):
        return "failed"
    return "sent"
