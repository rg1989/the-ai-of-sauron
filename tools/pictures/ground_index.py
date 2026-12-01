"""A zone's ground painting in the kit index, content/kit/index.json `grounds.<zone>`, as the board reads it
(web/js/board/diorama/kit-files.js groundUrl) and the content check checks it (game/content/check.py ground_files):

    {"file": "grounds/<name>.jpg", "px": [width, height], "sha256": ..., "bytes": ..., "usd": 0.06, "made": "<day>"}

The px are the file's real size, read from its head. The index is written as the repository keeps it
(json.dumps indent 1 and a newline), so no other entry changes.

    entry_of(path, made, usd) -> the entry
    put(index_file, zone, entry)
    has(index_file, zone, path) -> the index names this very file for the zone
"""

import hashlib
import json
from pathlib import Path

from tools.pictures.image_size import size_of


def entry_of(path: Path, made: str, usd: float) -> dict:
    data = path.read_bytes()
    width, height = size_of(data)
    return {
        "file": f"grounds/{path.name}",
        "px": [width, height],
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data),
        "usd": usd,
        "made": made,
    }


def put(index_file: Path, zone: str, entry: dict) -> None:
    index = json.loads(index_file.read_text()) if index_file.is_file() else {"version": 1, "pieces": {}}
    index.setdefault("grounds", {})[zone] = entry
    part = index_file.with_name(index_file.name + ".part")
    part.write_text(json.dumps(index, indent=1) + "\n")
    part.replace(index_file)


def has(index_file: Path, zone: str, path: Path) -> bool:
    if not index_file.is_file():
        return False
    entry = (json.loads(index_file.read_text()).get("grounds") or {}).get(zone) or {}
    return entry.get("file") == f"grounds/{path.name}"
