"""The turn prompt's LAST LINES part: recent log lines word for word, tagged with zone switches and witness scope.

Each logged `Line` records `seen_by` (the conscious non-hero figure ids in sight when it happened). When an NPC is
now in sight who was NOT there for earlier lines — or when nobody was there at all (`seen_by == []`) — those lines
are grouped under an explicit marker so NPCs never react to unwitnessed deeds, and rumours only travel plausibly
from an actual witness.
"""

from game.content.model import Content
from game.rules import sight
from game.rules.board import standing
from game.state.model import Game

LOG_LINES = 26
HEAD = (
    "LAST LINES, WORD FOR WORD (NPCs only know lines they witnessed: never let an NPC react to a line marked "
    "alone or witnessed only by others unless someone told them; rumours only spread plausibly from an actual "
    "witness):"
)


def log_part(game: Game, content: Content, limit: int = LOG_LINES) -> str:
    recent = game.log[-limit:]
    if not recent:
        return "LAST LINES: (the story is just beginning)"
    return "\n".join([HEAD, *_marked(recent, game, content)])


def _witness_tag(line, present: set[str], game: Game, content: Content) -> str:
    if line.seen_by is None:
        return ""
    if not line.seen_by:
        return "(alone — no NPC saw or heard this:)"
    if present - set(line.seen_by):
        names = [_figure_name(fid, game, content) for fid in line.seen_by]
        return f"(witnessed only by {', '.join(names)} — others here did not see or hear this:)"
    return "shared"


def _figure_name(fid: str, game: Game, content: Content) -> str:
    if fid in game.figures:
        return game.figures[fid].name
    person = content.act.people.get(fid)
    return person.name if person else fid


def _zone_name(game: Game, content: Content) -> str:
    zone = content.zones.get(game.zone)
    return zone.name if zone else game.zone


def _marked(recent: list, game: Game, content: Content) -> list[str]:
    shown = sight.in_sight(game, content)
    present = {f.id for f in game.here() if f.side != "hero" and standing(f) and f.id in shown}
    out, where, scope = [], game.zone, ""
    for line in recent:
        zone = line.zone or game.zone
        if zone != where:
            name = content.zones[zone].name if zone in content.zones else zone
            out.append(
                f"(back in {name}, not here:)" if zone != game.zone else f"(here, in {_zone_name(game, content)}:)"
            )
            where = zone
            scope = ""
        tag = _witness_tag(line, present, game, content)
        if tag and tag != scope:
            if tag == "shared":
                if scope:
                    out.append("(witnessed by those here now:)")
            else:
                out.append(tag)
            scope = tag
        out.append(f"{line.name}: {line.text}")
    return out
