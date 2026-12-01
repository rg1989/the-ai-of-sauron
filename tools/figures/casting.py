"""A world's casting sheet, content/worlds/<world>/casting.json: the one painting style and pose, each figure's
name, look, rig, clips, size and height (and a pose or style of its own: a wolf is not painted in a person's
A-pose), its variants (variants.py) and its props (props.py: things made from words). The tool makes a figure from
its row and nothing else.

    load(roots, world) -> Casting      CastingError (a plain sentence) when the sheet is missing or wrong
    pick(casting, ids) -> [Figure]     CastingError for an id the sheet does not have, or a variant's (variants.py:
                                       a variant has no painting or model of its own)
    presets(figure) -> Tripo's animation names of its clips ("preset:idle", "preset:quadruped:walk")
    prompt(casting, figure) -> the painting's text: style + look + pose (the figure's own style and pose first)
"""

import json
from dataclasses import dataclass, field

from tools.figures.props import Prop, read_props
from tools.figures.roots import Roots
from tools.figures.variants import Variant, read_variants

RIGS = ("biped", "quadruped")
# The clips Tripo retargets (the old project's rig_models.py CLIPS): a biped's presets, a quadruped's one walk.
CLIPS = {"biped": ("idle", "walk", "slash", "hurt", "fall"), "quadruped": ("walk",)}
SIZES = ("tiny", "small", "medium", "large")


class CastingError(Exception):
    pass


@dataclass(frozen=True)
class Figure:
    id: str
    name: str
    look: str
    rig: str
    clips: tuple[str, ...]
    size: str = "medium"
    tall: float = 1.0
    pose: str | None = None  # its own pose text, in place of the sheet's
    style: str | None = None  # its own style text, in place of the sheet's


@dataclass(frozen=True)
class Casting:
    world: str
    style: str
    pose: str
    figures: dict[str, Figure]
    variants: dict[str, Variant] = field(default_factory=dict)
    props: dict[str, Prop] = field(default_factory=dict)


def load(roots: Roots, world: str) -> Casting:
    path = roots.casting(world)
    if not path.is_file():
        raise CastingError(f"{world} has no casting sheet: {path} is missing.")
    try:
        doc = json.loads(path.read_text())
    except json.JSONDecodeError as bad:
        raise CastingError(f"{path} is not JSON: {bad}") from None
    problems = []
    figures = {fid: _figure(fid, row, problems) for fid, row in doc.get("figures", {}).items()}
    variants = read_variants(doc.get("variants", {}), figures, SIZES, problems)
    props = read_props(doc.get("props", {}), [*figures, *variants], problems)
    for key in ("style", "pose"):
        if not str(doc.get(key, "")).strip():
            problems.append(f"the sheet has no {key} text")
    if problems:
        raise CastingError(f"{path}: " + "; ".join(problems) + ".")
    return Casting(world, doc["style"], doc["pose"], figures, variants, props)


def _figure(fid: str, row: dict, problems: list[str]) -> Figure:
    rig = row.get("rig")
    clips = tuple(row.get("clips") or ())
    if rig not in RIGS:
        problems.append(f"{fid}: rig {rig!r} is not one of {', '.join(RIGS)}")
    else:
        wrong = [clip for clip in clips if clip not in CLIPS[rig]]
        if wrong or not clips:
            problems.append(f"{fid}: a {rig} has the clips {', '.join(CLIPS[rig])}, not {list(clips)}")
    for key in ("name", "look"):
        if not str(row.get(key, "")).strip():
            problems.append(f"{fid}: no {key}")
    size = row.get("size", "medium")
    if size not in SIZES:
        problems.append(f"{fid}: size {size!r} is not one of {', '.join(SIZES)}")
    tall = row.get("tall", 1.0)
    if not isinstance(tall, int | float) or tall <= 0:
        problems.append(f"{fid}: tall must be a number above 0")
    own = {key: row.get(key) for key in ("pose", "style")}
    for key, text in own.items():
        if text is not None and not str(text).strip():
            problems.append(f"{fid}: its own {key} is empty (leave it out to use the sheet's)")
    return Figure(fid, row.get("name", ""), row.get("look", ""), rig, clips, size, tall, own["pose"], own["style"])


def pick(casting: Casting, ids: list[str]) -> list[Figure]:
    things = [fid for fid in ids if fid in casting.props]
    if things:
        raise CastingError(f"{', '.join(things)}: a prop is made with prop {casting.world} <id>, not with this.")
    named = [casting.variants[fid] for fid in ids if fid in casting.variants]
    if named:
        which = ", ".join(f"{v.id} is a variant of {v.of}" for v in named)
        raise CastingError(f"{which}: it has no painting or model of its own (adopt writes its entry).")
    unknown = [fid for fid in ids if fid not in casting.figures]
    if unknown:
        known = ", ".join(casting.figures)
        raise CastingError(f"The casting sheet of {casting.world} has no {', '.join(unknown)} (it has {known}).")
    return [casting.figures[fid] for fid in ids]


def presets(figure: Figure) -> list[str]:
    if figure.rig == "quadruped":
        return [f"preset:quadruped:{clip}" for clip in figure.clips]
    return [f"preset:{clip}" for clip in figure.clips]


def prompt(casting: Casting, figure: Figure) -> str:
    return (figure.style or casting.style) + figure.look + (figure.pose or casting.pose)
