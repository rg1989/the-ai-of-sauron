"""The acts registry: everything the DM can do, one module each (docs/integration.md section 5, SPEC section 12).

Each module exports ACT = Act(name, fields, doc, apply). The reply check (game/dm/reply.py) and the contract text of
the system prompt (game/dm/prompt.py) are built from this registry, so adding an action is one file and one test.
`apply(stage, name, fields, ctx)` runs one action against the stagehand or raises Refused. In an engine ask (no
player spoke: ctx.hero is None) only an act marked `engine` runs: the engine has done what happened, the DM tells it.
A field name means one thing in every act (its kind, choices and range): two acts that disagree are an error here.
"""

from game.dm.acts import (
    attack,
    bond,
    catch,
    check,
    drop,
    emote,
    end_turn,
    equip,
    fight,
    flee,
    give,
    interlude,
    join_party,
    leave_party,
    move,
    pick_up,
    quest,
    rest,
    spawn,
    steal,
    stow,
    travel,
    unlock,
    walk,
)
from game.dm.acts.base import Act, Ctx, Field
from game.table.refusal import Refused

ENGINE_ASK = "no {act} here: this is the engine's ask and it is done already. Send only say steps (an emote at most)."

# the contract order (docs/contracts.md section 5)
MODULES = (walk, spawn, give, drop, pick_up, equip, stow, attack, move, check, steal, fight, catch, flee)
MODULES += (join_party, leave_party, travel, unlock, rest, quest, bond, interlude, emote, end_turn)
ACTS: dict[str, Act] = {module.ACT.name: module.ACT for module in MODULES}


def merge_fields(registry) -> dict[str, Field]:
    """Every field name once, as the first act that names it defines it; two definitions that differ in kind,
    choices or range raise ValueError (the reply schema has one entry a name)."""
    merged: dict[str, Field] = {}
    for act in registry:
        for f in act.fields:
            known = merged.setdefault(f.name, f)
            if known.spec() != f.spec():
                raise ValueError(f"act {act.name!r} defines field {f.name!r} unlike another act: {f.spec()}")
    return merged


FIELDS = merge_fields(ACTS.values())


def apply(stage, name: str, fields: dict, ctx: Ctx) -> None:
    act = ACTS.get(name)
    if act is None:
        raise Refused(f"unknown act {name!r}; use one of {', '.join(ACTS)}.")
    if ctx.hero is None and not act.engine:
        raise Refused(ENGINE_ASK.format(act=name))
    act.apply(stage, fields, ctx)


def engine_act(name: str) -> bool:
    """The act may run in an engine ask (an emote)."""
    act = ACTS.get(name)
    return act is not None and act.engine


def required(name: str) -> tuple[str, ...]:
    return tuple(f.name for f in ACTS[name].fields if f.required)


def optional(name: str) -> tuple[str, ...]:
    return tuple(f.name for f in ACTS[name].fields if not f.required)


def field_kinds() -> dict[str, str]:
    """Each field name, with its kind (text, int, list, choice)."""
    return {name: f.kind for name, f in FIELDS.items()}


def field_help() -> dict[str, str]:
    return {name: f.help for name, f in FIELDS.items()}


def choices() -> dict[str, tuple[str, ...]]:
    return {name: f.choices for name, f in FIELDS.items() if f.choices}


def field(name: str) -> Field:
    """The one definition of a field name."""
    return FIELDS[name]


def contract_text(docs: dict[str, str] | None = None, skip=()) -> str:
    """One line per act for the system prompt: '- name {field, optional?}: rule'. `docs`: an act's rule in this
    act's words (the catch line of a slay act: game/rules/defeat.py); `skip`: acts this act does not offer."""
    lines = []
    for act in ACTS.values():
        if act.name in skip:
            continue
        names = [f.name if f.required else f"{f.name}?" for f in act.fields]
        lines.append(f"- {act.name} {{{', '.join(names)}}}: {(docs or {}).get(act.name, act.doc)}")
    return "\n".join(lines)
