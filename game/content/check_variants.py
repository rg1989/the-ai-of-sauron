"""The figure entries as written (LESSONS R7: the page loads content/catalog/figures.json as it is, and resolves the
variants itself): a variant names a figure that exists and is not itself a variant, gives only what a variant may
give, and has its own looks; a `tint` is a colour "#rrggbb"; no looks is still the figure tool's placeholder (a
person must have looked at the model).

    problems(content) -> [str]
"""

import json
import re
from pathlib import Path

from game.content.model import Content
from game.content.variants import OWN_FIELDS

PLACEHOLDER = "LOOK AT THE MODEL AND WRITE THIS"  # tools/figures/adopt.py writes it into a new entry
COLOUR = re.compile(r"#[0-9a-fA-F]{6}")


def problems(content: Content) -> list[str]:
    path = Path(content.root) / "catalog" / "figures.json"
    if not path.is_file():
        return []
    figures = json.loads(path.read_text())
    out = []
    for key, entry in figures.items():
        out += _tint(key, entry) + _looks(key, entry)
        if "of" in entry:
            out += _variant(key, entry, figures)
    return out


def _tint(key: str, entry: dict) -> list[str]:
    tint = entry.get("tint")
    if tint is None or (isinstance(tint, str) and COLOUR.fullmatch(tint)):
        return []
    return [f"figure {key}: tint {tint!r} is not a colour written #rrggbb"]


def _looks(key: str, entry: dict) -> list[str]:
    if str(entry.get("looks", "")).strip() == PLACEHOLDER:
        return [f"figure {key}: its looks is still the placeholder: look at the model from three sides and write it"]
    return []


def _variant(key: str, entry: dict, figures: dict) -> list[str]:
    out = []
    base = figures.get(entry["of"])
    if base is None:
        out.append(f"figure {key}: it is a variant of {entry['of']}, which is not in catalog/figures.json")
    elif "of" in base:
        out.append(f"figure {key}: it is a variant of {entry['of']}, which is itself a variant (of {base['of']})")
    extra = [field for field in entry if field != "of" and field not in OWN_FIELDS]
    if extra:
        allowed = ", ".join(OWN_FIELDS)
        out.append(f"figure {key}: a variant gives only {allowed}; it also gives {', '.join(extra)}")
    if not str(entry.get("looks", "")).strip():
        out.append(f"figure {key}: a variant needs looks of its own")
    return out
