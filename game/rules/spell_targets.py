"""Who a spell reaches (game/rules/casting.py): range and sight, a sphere, the figures chosen or the nearest.

    reached(game, content, job, target, asked) -> str | None    fills job.reached, or says why not
    can_reach(game, content, job, fig) -> str | None             range and a clear line (a touch spell closes in)
    areas(game, content, me, entry) -> {foe id: [[x, y]]}         a cone's or a cube's squares for each foe in reach

A sphere (`area`) reaches every creature within that many squares of the target's square, the party too; one that
is neither friend nor foe is never caught (refused). A cone or a cube (`shape`, game/rules/shape_reach.py) reaches as
far as its size, starts at the caster, points at the target and catches every creature in it the caster can see,
the same way. A spell for several (`targets`: Bless, Bane, Aid) reaches the
figures `asked` when sent, else the target and the nearest others it may reach; rays and darts go round them.
"""

from types import SimpleNamespace

from game.content.model import Content
from game.rules import armour, shape_reach, spared
from game.rules.board import open_doors, opposed, same_team
from game.rules.grid import distance, line_of_sight
from game.rules.spell_entries import aim_of
from game.state.model import Figure, Game


def _range_of(entry: dict) -> int:
    reach = entry.get("range")
    if entry.get("shape"):
        return int(entry["shape"]["size"])  # a cone or a cube reaches as far as it is long
    if reach == "touch":
        return 1
    return 0 if reach == "self" else int(reach or 0)


def can_reach(game: Game, content: Content, job, fig: Figure) -> str | None:
    """Range and sight; a touch spell closes in later (_close_in)."""
    gap = distance(job.me.cell, fig.cell)
    if job.entry.get("range") == "touch":
        return None
    if gap > _range_of(job.entry):
        return f"{fig.name} is out of range of the {job.entry['name'].lower()} ({gap} squares)."
    if gap and not line_of_sight(content.zones[job.me.zone], job.me.cell, fig.cell, open_doors(game, job.me.zone)):
        return f"{job.me.name} cannot see {fig.name} from there."
    return None


def reached(game: Game, content: Content, job, target: Figure, asked) -> str | None:
    entry = job.entry
    if entry.get("smite"):
        job.reached = [target]
        return None
    why = can_reach(game, content, job, target)
    if why:
        return why
    if entry.get("shape"):
        return _shaped(game, content, job, target)
    if entry.get("area"):
        job.reached = job.reach_around(target, int(entry["area"]))
        return _stray(job, content)
    burst = entry.get("burst")
    if burst:
        why = _stray(job, content, job.reach_around(target, int(burst.get("area", 1))))
        if why:
            return why
    most = _most(job)
    chosen = [str(t) for t in asked] if asked else []
    if chosen and target.id not in chosen:
        chosen = [target.id, *chosen]
    if chosen:
        why = _chosen(game, content, job, chosen, most)
    else:
        job.reached = [target] + (_nearest(game, content, job, target, most - 1) if "targets" in entry else [])
        why = None
    return why or next((w for w in (_suits(job, f, content) for f in job.reached) if w), None)


def _stray(job, content: Content, figs=None) -> str | None:
    """An area that would catch a person the act spares (a harmful spell: their sentence) or a neutral figure."""
    caught = job.reached if figs is None else figs
    kept = [f for f in caught if f.id != job.me.id and spared.sentence(content, f)]
    if kept and aim_of(job.entry) == "foe":
        return spared.sentence(content, kept[0])
    stray = next((f for f in caught if _neutral(job.me, f)), None)
    return f"The {job.entry['name'].lower()} would catch {stray.name}, who is no foe." if stray else None


def _shaped(game: Game, content: Content, job, target: Figure) -> str | None:
    """A cone or a cube from the caster toward the target: the target must be in it."""
    job.area = shape_reach.covered(game, content, job.me, job.entry, target.cell)
    job.reached = shape_reach.caught(game, job.me, job.area)
    if target not in job.reached:
        return f"{target.name} is not in the {job.entry['name'].lower()}."
    return _stray(job, content)


def areas(game: Game, content: Content, me: Figure, entry: dict) -> dict[str, list[list[int]]]:
    """For each standing foe a cone or a cube could be aimed at now (range and sight), the squares it would cover."""
    job = SimpleNamespace(me=me, entry=entry)
    out = {}
    for fig in game.figures.values():
        if fig.zone != me.zone or fig.status != "here" or not _fits(job, fig):
            continue
        if can_reach(game, content, job, fig) is None:
            out[fig.id] = [list(c) for c in shape_reach.covered(game, content, me, entry, fig.cell)]
    return out


def _suits(job, fig: Figure, content: Content) -> str | None:
    kind = (job.entry.get("effect") or {}).get("kind")
    if kind == "mage-armor" and fig.side != "hero":
        return f"Mage Armor needs a hero's Dexterity: the board does not know {fig.name}'s."
    if kind == "mage-armor" and armour.body_of(fig.wears, content) is not None:
        return f"{fig.name} wears armour: Mage Armor is for a creature that wears none."
    if kind == "weapon" and not job.weapon_of(fig, content):
        return f"{fig.name} holds no weapon for the magic weapon."
    return None


def _neutral(me: Figure, fig: Figure) -> bool:
    return fig.id != me.id and not same_team(me, fig) and not opposed(me, fig)


def _most(job) -> int:
    """How many figures the spell may reach: its targets, or one for each ray or dart."""
    entry = job.entry
    up = max(0, job.slot - int(entry.get("level", 0)))
    higher = entry.get("higher") or {}
    for key in ("targets", "rays", "darts"):
        if key in entry:
            return int(entry[key]) + int(higher.get(key, 0)) * up
    return 1


def _fits(job, fig: Figure) -> bool:
    aim = aim_of(job.entry)
    if aim == "foe":
        return fig.id != job.me.id and opposed(job.me, fig) and not same_team(job.me, fig) and not fig.down
    return fig.id == job.me.id or same_team(job.me, fig)


def _chosen(game: Game, content: Content, job, chosen: list[str], most: int) -> str | None:
    if len(chosen) > most:
        return f"{job.entry['name']} reaches {most} at most."
    found = []
    for fid in dict.fromkeys(chosen):
        fig = game.figures.get(fid)
        if fig is None or fig.status != "here" or fig.zone != job.me.zone:
            return f"{fig.name if fig else fid} is not here."
        if not _fits(job, fig):
            return f"{job.entry['name']} cannot reach {fig.name}."
        why = _out_of_touch(job, fig) if fid != chosen[0] else None
        why = why or can_reach(game, content, job, fig)
        if why:
            return why
        found.append(fig)
    job.reached = found
    return None


def _out_of_touch(job, fig: Figure) -> str | None:
    """A touch spell's other creatures (Longstrider cast higher) are touched where the caster stands: the caster
    closes in on its first target only."""
    if job.entry.get("range") != "touch" or fig.id == job.me.id or distance(job.me.cell, fig.cell) <= 1:
        return None
    return f"{fig.name} is too far for the touch of the {job.entry['name'].lower()}."


def _nearest(game: Game, content: Content, job, target: Figure, count: int) -> list[Figure]:
    if count <= 0:
        return []
    others = [f for f in game.figures.values() if f.zone == job.me.zone and f.status == "here" and f.id != target.id]
    others = [f for f in others if _fits(job, f) and can_reach(game, content, job, f) is None]
    others = [f for f in others if _out_of_touch(job, f) is None]
    others.sort(key=lambda f: (distance(target.cell, f.cell), f.id))
    return others[:count]


def nearest_foe(game: Game, content: Content, job, near: Figure) -> Figure | None:
    """The standing foe nearest to `near` that the spell can reach, or None."""
    found = _nearest(game, content, job, near, 1)
    return found[0] if found and found[0].id != near.id else None
