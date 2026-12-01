"""The DM's reply: the JSON schema of the `reply` tool and the strict parse into steps (docs/contracts.md section 5).

ACTS, OPTIONAL and the field kinds are read from the acts registry (game/dm/acts/), the single source for both
REPLY_SCHEMA and parse(). A problem is one short sentence the brain can act on in a repair round; turn.py sends
them back as REFUSED lines.
"""

from dataclasses import dataclass

from game.dm import acts as registry
from game.dm.tidy import tidy

MAX_STEPS = 12

# Everything below is read from the acts registry (game/dm/acts/): one source for the schema, the check and the prompt.
ACTS: dict[str, tuple[str, ...]] = {name: registry.required(name) for name in registry.ACTS}  # act -> must have
OPTIONAL: dict[str, tuple[str, ...]] = {  # act -> may have besides
    name: registry.optional(name) for name in registry.ACTS if registry.optional(name)
}
_KINDS = registry.field_kinds()
INT_FIELDS = tuple(name for name, kind in _KINDS.items() if kind == "int")
LIST_FIELDS = tuple(name for name, kind in _KINDS.items() if kind == "list")
CHOICES = registry.choices()
FIELD_HELP = registry.field_help()


@dataclass(frozen=True)
class Say:
    by: str
    text: str
    mood: str = ""


@dataclass(frozen=True)
class Do:
    act: str
    fields: dict


Step = Say | Do


def _field_schema(name: str) -> dict:
    if name in INT_FIELDS:
        spec = registry.field(name)
        bounds = {"minimum": spec.low, "maximum": spec.high}
        given = {key: value for key, value in bounds.items() if value is not None}
        return {"type": "integer", **given, "description": FIELD_HELP[name]}
    if name in LIST_FIELDS:
        return {"type": "array", "items": {"type": "string"}, "description": FIELD_HELP[name]}
    if name in CHOICES:
        return {"type": "string", "enum": list(CHOICES[name]), "description": FIELD_HELP[name]}
    return {"type": "string", "description": FIELD_HELP[name]}


def _all_fields() -> list[str]:
    names: list[str] = []
    for fields in [*ACTS.values(), *OPTIONAL.values()]:
        names.extend(f for f in fields if f not in names)
    return names


def _build_schema() -> dict:
    say_schema = {
        "type": "object",
        "properties": {
            "by": {"type": "string", "description": "narrator, or the id of a figure on the BOARD (never a hero)"},
            "text": {"type": "string", "description": "the words spoken aloud, natural in length for the speaker"},
            "mood": {"type": "string", "description": "how it is said: a few words"},
        },
        "required": ["by", "text"],
    }
    do_props = {"act": {"type": "string", "enum": list(ACTS)}}
    do_props.update({name: _field_schema(name) for name in _all_fields()})
    do_schema = {"type": "object", "properties": do_props, "required": ["act"]}
    step = {"type": "object", "properties": {"say": say_schema, "do": do_schema}}
    return {
        "type": "object",
        "properties": {
            "steps": {"type": "array", "maxItems": MAX_STEPS, "items": step},
            "uses_action": {"type": "boolean", "description": "in a fight: did the hero's talk or trick do something"},
            "replies": {
                "type": "array",
                "maxItems": 4,
                "items": {"type": "string", "maxLength": 60},
                "description": "2 to 4 short things any hero could say or do next, first person or imperative",
            },
        },
        "required": ["steps", "uses_action"],
    }


REPLY_SCHEMA = _build_schema()


def uses_action(raw: object) -> bool:
    """The reply's top-level uses_action; anything but a real true is false."""
    return isinstance(raw, dict) and raw.get("uses_action") is True


def parse(raw: object) -> tuple[list[Step], list[str]]:
    """The reply object as steps, and the problems found (empty when the shape is right)."""
    indexed, problems = parse_indexed(raw)
    return [step for _, step in indexed], problems


def parse_indexed(raw: object) -> tuple[list[tuple[int, Step]], list[str]]:
    """The reply object as (1-based raw step index, Step) pairs, and the problems found."""
    if not isinstance(raw, dict):
        return [], ["The reply must be one JSON object with 'steps' and 'uses_action'."]
    items = raw.get("steps")
    if not isinstance(items, list):
        return [], ["The reply needs 'steps': a list of say and do steps."]
    if not items:
        return [], ["The reply has no steps: send at least one say."]
    steps: list[tuple[int, Step]] = []
    problems: list[str] = []
    if len(items) > MAX_STEPS:
        problems.append(f"The reply has {len(items)} steps: send at most {MAX_STEPS} steps.")
    for n, item in enumerate(items[:MAX_STEPS], start=1):
        step, problem = _step(n, item)
        if problem:
            problems.append(problem)
            continue
        steps.append((n, step))
        # A check ends the steps: the DM is asked again with the result, so nothing may run before the dice.
        if isinstance(step, Do) and step.act == "check":
            break
    return steps, problems


def _step(n: int, item: object) -> tuple[Step | None, str | None]:
    if isinstance(item, dict):
        item = {key: value for key, value in item.items() if value is not None}  # {"say": {...}, "do": null}
    if not isinstance(item, dict) or len(item) != 1 or not ({"say", "do"} & set(item)):
        return None, f'step {n}: a step is {{"say": {{...}}}} or {{"do": {{...}}}}.'
    if "say" in item:
        return _say(n, item["say"])
    return _do(n, item["do"])


def _say(n: int, body: object) -> tuple[Say | None, str | None]:
    if not isinstance(body, dict):
        return None, f"step {n}: a say is an object with 'by', 'text' and 'mood'."
    by = body.get("by")
    if not isinstance(by, str) or not by.strip():
        return None, f"step {n}: a say needs 'by' (narrator or a figure id)."
    text = body.get("text")
    if not isinstance(text, str) or not text.strip():
        return None, f"step {n}: a say needs words in 'text'."
    mood = body.get("mood")
    return Say(by.strip(), tidy(text), mood.strip() if isinstance(mood, str) else ""), None


def _do(n: int, body: object) -> tuple[Do | None, str | None]:
    if not isinstance(body, dict):
        return None, f"step {n}: a do is an object with 'act' and its fields."
    body = {str(key).strip(): value for key, value in body.items()}  # "emote " is "emote"
    act = body.get("act")
    if act not in ACTS:
        return None, f"step {n}: unknown act {act!r}; use one of {', '.join(ACTS)}."
    fields: dict = {}
    for name in ACTS[act]:
        if _blank(body.get(name)):
            return None, f"step {n}: {act} needs '{name}'."
        fields[name] = body[name]
    for name in OPTIONAL.get(act, ()):
        if not _blank(body.get(name)):
            fields[name] = body[name]
    for name, value in list(fields.items()):
        fixed, problem = _check_field(act, name, value)
        if problem:
            return None, f"step {n}: {problem}"
        fields[name] = fixed
    return Do(act, fields), None


def _blank(value: object) -> bool:
    """Missing, null or only spaces."""
    return value is None or (isinstance(value, str) and not value.strip())


def _check_field(act: str, name: str, value: object) -> tuple[object, str | None]:
    if name in INT_FIELDS:
        return _whole_number(act, name, value)
    if name in LIST_FIELDS:
        if isinstance(value, list) and value and all(isinstance(v, str) and v for v in value):
            return value, None
        return value, f"{act} '{name}' must be a list of figure ids."
    if not isinstance(value, str):
        return value, f"{act} '{name}' must be text ({FIELD_HELP[name]})."
    if name in CHOICES and value not in CHOICES[name]:
        return value, f"{act} '{name}' must be one of {', '.join(CHOICES[name])}."
    return value.strip(), None


def _whole_number(act: str, name: str, value: object) -> tuple[object, str | None]:
    if isinstance(value, str) and value.strip().isdigit():
        value = int(value.strip())
    if isinstance(value, bool) or not isinstance(value, int):
        return value, f"{act} '{name}' must be a whole number."
    spec = registry.field(name)
    low = spec.low if spec.low is not None else value
    high = spec.high if spec.high is not None else value
    if not low <= value <= high:
        return value, f"{act} '{name}' must be from {low} to {high} ({FIELD_HELP[name]})."
    return value, None
