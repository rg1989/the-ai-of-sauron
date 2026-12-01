"""A zone's light (docs/notes/last-look.md piece 2; web/js/board/diorama/lighting.js): its `diorama.lighting` is a
preset's name ("sky": the story's hour picks one) or the zone's own values over a preset:
`{"preset": "dusk", "sun": {"colour", "strength", "from"}, "sky": {"top", "bottom", "strength"}, "shadow", "ground",
"seen", "cutout", "shade", "haze", "lamps", "indoor", "indoorFill", "figureFill", "post": {"glow", "glowFrom",
"vignette", "blur"}}`, every field a preset's own (web/js/board/diorama/presets.js says what each is). A colour is
"#rrggbb", a number 0 or more, a list three numbers 0 or more, the sun's `from` three numbers [east, up, south].

    PRESETS                    the board's preset names (a test reads presets.js for them)
    problems(content) -> list[str]
"""

import re

from game.content.model import Content

PRESETS = ("day", "dusk", "night", "overcast", "torch")
NAMES = ("sky", *PRESETS)
PARTS = {"sun": ("colour", "strength", "from"), "sky": ("top", "bottom", "strength"),
         "post": ("glow", "glowFrom", "vignette", "blur")}  # fmt: skip
COLOURS = {"haze", "sun.colour", "sky.top", "sky.bottom"}
LISTS = {"ground", "seen", "cutout", "shade", "indoor", "indoorFill", "figureFill"}
FIELDS = ("preset", "sun", "sky", "shadow", "ground", "seen", "cutout", "shade", "haze", "lamps", "indoor",
          "indoorFill", "figureFill", "post")  # fmt: skip
COLOUR = re.compile(r"#[0-9a-fA-F]{6}")


def problems(content: Content) -> list[str]:
    out = []
    for zone in content.zones.values():
        diorama = zone.diorama if isinstance(zone.diorama, dict) else {}
        lighting = diorama.get("lighting")
        head = f"zone {zone.id}: lighting"
        if isinstance(lighting, dict):
            out += _own(head, lighting)
        elif lighting is not None and lighting not in NAMES:
            out.append(f"{head} {lighting!r} is not a preset ({', '.join(NAMES)})")
    return out


def _own(head: str, lighting: dict) -> list[str]:
    out = []
    preset = lighting.get("preset")
    if preset is not None and preset not in NAMES:
        out.append(f"{head} preset {preset!r} is not a preset ({', '.join(NAMES)})")
    for key in lighting:
        if key not in FIELDS:
            out.append(f"{head} {key} is not a field of a light ({', '.join(FIELDS)})")
    for key in FIELDS[1:]:
        if key in lighting:
            out += _part(head, key, lighting[key]) if key in PARTS else _value(head, key, lighting[key])
    return out


def _part(head: str, name: str, part) -> list[str]:
    if not isinstance(part, dict):
        return [f"{head} {name} is an object ({', '.join(PARTS[name])}), not {part!r}"]
    out = []
    for key, value in part.items():
        if key not in PARTS[name]:
            out.append(f"{head} {name}.{key} is not a field of it ({', '.join(PARTS[name])})")
        elif key == "from":
            out += _from(head, value)
        else:
            out += _value(head, f"{name}.{key}", value)
    return out


def _value(head: str, key: str, value) -> list[str]:
    if key in COLOURS:
        ok = isinstance(value, str) and COLOUR.fullmatch(value)
        return [] if ok else [f"{head} {key} {value!r} is not a colour written #rrggbb"]
    if key in LISTS:
        ok = isinstance(value, list) and len(value) == 3 and all(_number(k) for k in value)
        return [] if ok else [f"{head} {key} {value!r} is three numbers 0 or more [red, green, blue]"]
    return [] if _number(value) else [f"{head} {key} {value!r} is a number 0 or more"]


def _from(head: str, value) -> list[str]:
    numbers = isinstance(value, list) and len(value) == 3 and all(isinstance(k, int | float) for k in value)
    if numbers and any(value):
        return []
    return [f"{head} sun.from {value!r} is three numbers [east, up, south], not all 0"]


def _number(value) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and value >= 0
