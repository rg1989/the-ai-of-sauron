"""Variants of one model (docs/contracts.md 1.4): an entry of content/catalog/figures.json with `"of": "<key>"` is
the same model as the entry it names, with its own `size`, `tall`, `tint` and `looks`. The rest (the model's file
and what is read from it) is always the named entry's.

    resolve(figures) -> dict     every entry complete; a variant keeps `of`. A variant of nothing or of a variant
                                 stays as written: game/content/check_variants.py names it.

The page resolves the catalogue it fetches the same way (web/js/board/figures/variants.js).
"""

MODEL_FIELDS = ("file", "clips", "bones", "front", "moves", "hide", "emotes", "offsets")  # always the named entry's
OWN_FIELDS = ("size", "tall", "tint", "looks")  # what a variant may give besides `of`


def resolve(figures: dict) -> dict:
    return {key: _resolved(entry, figures) for key, entry in figures.items()}


def base_of(entry: dict, figures: dict) -> dict | None:
    """The entry a variant is of, or None when it names nothing or names a variant."""
    base = figures.get(entry.get("of"))
    if not isinstance(base, dict) or "of" in base:
        return None
    return base


def _resolved(entry: dict, figures: dict) -> dict:
    if "of" not in entry:
        return entry
    base = base_of(entry, figures)
    if base is None:
        return entry
    own = {key: value for key, value in entry.items() if key not in MODEL_FIELDS}
    return {**base, **own}
