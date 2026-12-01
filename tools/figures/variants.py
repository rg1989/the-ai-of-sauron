"""The variants of a casting sheet: `"variants": {"<id>": {"of": "<figure id>", "name": ..., "size": ..., "tall": ...,
"tint": "#rrggbb"}}`. A variant is the same model as a figure of the same sheet with its own size, height and tint
(docs/contracts.md 1.4, game/content/variants.py): nothing to paint, model or shrink, only its catalogue entry.

    read_variants(rows, figures, sizes, problems) -> {id: Variant}     each wrong row adds a sentence to `problems`
    split(casting, ids) -> (figure ids, [Variant])            the variants named among the ids
    entry_of(world, variant, old, book) -> the catalogue entry  Stop when the model's entry is not adopted yet
    plan_line(world, variant, book) -> the line `plan` shows
"""

import re
from dataclasses import dataclass

from tools.figures.stop import Stop

PLACEHOLDER = "LOOK AT THE MODEL AND WRITE THIS"  # tools/figures/adopt.py
FIELDS = ("of", "name", "size", "tall", "tint")
COLOUR = re.compile(r"#[0-9a-fA-F]{6}")


@dataclass(frozen=True)
class Variant:
    id: str
    of: str
    name: str
    size: str | None = None
    tall: float | None = None
    tint: str | None = None


def read_variants(rows: dict, figures: dict, sizes: tuple, problems: list[str]) -> dict:
    out = {}
    for vid, row in rows.items():
        if vid in figures:
            problems.append(f"{vid}: it is a figure and a variant; give the variant another id")
        out[vid] = _variant(vid, row, figures, sizes, problems)
    return out


def _variant(vid: str, row: dict, figures: dict, sizes: tuple, problems: list[str]) -> Variant:
    extra = [key for key in row if key not in FIELDS]
    if extra:
        problems.append(f"{vid}: a variant gives only {', '.join(FIELDS)}, not {', '.join(extra)}")
    if row.get("of") not in figures:
        problems.append(f"{vid}: it is a variant of {row.get('of')!r}, which is not a figure of this sheet")
    if not str(row.get("name", "")).strip():
        problems.append(f"{vid}: no name")
    if row.get("size") is not None and row["size"] not in sizes:
        problems.append(f"{vid}: size {row['size']!r} is not one of {', '.join(sizes)}")
    tall = row.get("tall")
    if tall is not None and (not isinstance(tall, int | float) or tall <= 0):
        problems.append(f"{vid}: tall must be a number above 0")
    tint = row.get("tint")
    if tint is not None and not (isinstance(tint, str) and COLOUR.fullmatch(tint)):
        problems.append(f"{vid}: tint {tint!r} is not a colour written #rrggbb")
    return Variant(vid, row.get("of", ""), row.get("name", ""), row.get("size"), tall, tint)


def split(casting, ids: list[str]) -> tuple[list[str], list[Variant]]:
    named = [casting.variants[vid] for vid in ids if vid in casting.variants]
    return [fid for fid in ids if fid not in casting.variants], named


def entry_of(world: str, variant: Variant, old: dict, book: dict) -> dict:
    model = f"{world}/{variant.of}"
    if model not in book:
        raise Stop(
            f"{variant.id}: it is a variant of {variant.of}, whose entry {model} is not in the catalogue yet: "
            f"run adopt {world} {variant.of} first."
        )
    entry = {"of": model}
    for key in ("size", "tall", "tint"):
        if getattr(variant, key) is not None:
            entry[key] = getattr(variant, key)
    entry["looks"] = old.get("looks") or PLACEHOLDER
    return entry


def plan_line(world: str, variant: Variant, book: dict) -> str:
    entry = book.get(f"{world}/{variant.id}")
    if not entry:
        state = "to adopt"
    elif entry.get("looks", PLACEHOLDER) == PLACEHOLDER:
        state = "adopted; looks to write (look at the model from three sides)"
    else:
        state = "adopted"
    return f"  {variant.id:<12} variant of {variant.of}; {state}; left: nothing to pay"
