"""Hide in a fight (SRD 5.2.1): only while no standing foe can see the hero; a Dexterity (Stealth) check against DC
15; on a success the hero is Hidden (game/rules/marks.py). A foe sees a hero by the one rule of every notice
(game/rules/notice_rule.py: its cone out to its `sight`, its hearing ring, a clear line), as a hostile on watch does.

    seers(game, content, fig) -> [foes]       the standing foes on its zone that see its square now
    refusal(game, content, fig) -> str | None "A foe can see Roman: nowhere to hide."
    stealth(game, content, fig, rng) -> {"rolls", "natural", "bonus", "total", "dc", "adv", "dis", "success", "notes"}
    find(game, content, foe_id) -> [hero ids] at the start of a foe's turn, the hidden heroes it sees are found

The Stealth check is the hero's own (Figure.checks): armour with "Stealth: disadvantage" and armour the hero is not
trained in give disadvantage, so does a jinx (game/rules/jinx.py), a halfling's Luck rerolls a 1, a held Bardic
Inspiration die mends a failure it can.
"""

from game.content.model import Content
from game.rules import armour, checks, jinx, marks, riders
from game.rules.board import in_zone, open_doors, opposed, standing
from game.rules.notice_rule import notices
from game.rules.sheets import untrained_armour
from game.state.model import Figure, Game

DC = 15


def seers(game: Game, content: Content, fig: Figure) -> list[Figure]:
    zone = content.zones[fig.zone]
    doors = open_doors(game, zone.id)
    foes = [f for f in in_zone(game, fig.zone) if standing(f) and opposed(f, fig)]
    return [f for f in foes if notices(zone, f, fig.cell, doors, fig.sneaking)]


def refusal(game: Game, content: Content, fig: Figure) -> str | None:
    if seers(game, content, fig):
        return f"A foe can see {fig.name}: nowhere to hide."
    return None


def stealth(game: Game, content: Content, fig: Figure, rng=None) -> dict:
    notes = []
    heavy = armour.stealth_note(fig.wears, content)
    if heavy:
        notes.append(heavy)
    jinxed = jinx.edge(game, fig)  # a mishap of the DM's patience
    if jinxed:
        notes.append(jinxed)
    dis = bool(heavy) or untrained_armour(game, content, fig) or bool(jinxed)
    lucky = riders.lucky(game, content, fig)
    out = checks.check(fig, "stealth", DC, rng, dis=dis, lucky=lucky)
    jinx.spend(game, fig)
    mended = riders.inspired_check(fig, out, rng)
    if mended:
        notes.append(mended)
    return {**out, "notes": notes}


def find(game: Game, content: Content, foe_id: str) -> list[str]:
    fight = game.fight
    foe = game.figures.get(foe_id)
    if fight is None or foe is None or not fight.hidden or not standing(foe):
        return []
    zone = content.zones[foe.zone]
    doors = open_doors(game, zone.id)
    found = []
    for fid in list(fight.hidden):
        fig = game.figures.get(fid)
        if fig is not None and fig.zone == foe.zone and opposed(foe, fig):
            if notices(zone, foe, fig.cell, doors, fig.sneaking):
                marks.reveal(game, fid)
                found.append(fid)
    return found
