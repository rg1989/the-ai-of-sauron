"""The stagehand's romance (docs/notes/mature.md, points 5 and 6): a bond moves one step, an interlude opens and
closes. Each change is one quiet state beat; a bond's carries the calm note every screen shows when it plays.

    bond(stage, hero, person, to, talking)   the DM's bond, or Refused with the reason; a move up keeps the person's
                                             pace and limit (game/table/romance_pace.py; `talking`: the reply
                                             answers that hero's player)
    open_interlude(stage, hero, people, card) the DM's interlude (card None: the first person's own), or Refused
    close_interlude(stage)                   the end of the reply that opened it (game/dm/turn.py); nothing if none

Only in a mature act (game/content/mature.py) and outside a fight. A bond is between a hero and a person with a
romance in the same zone; an interlude is with people standing here who are lover with the hero (close was enough
until the final play of The Invitation: an interlude opened for anyone close, even one whose `refuses` forbade it).
"""

from game.content.mature import cards, is_mature, romance_of
from game.state.romance import BONDS, INTERLUDE, bond_of, set_bond
from game.table import romance_pace
from game.table.refusal import Refused, refuse_if

IN_A_FIGHT = "Not in a fight."
NOT_A_HERO = "'{id}' is not a hero: hero is a hero's id from the BOARD."


def bond(stage, hero: str, person: str, to: str, talking: bool = False) -> None:
    game = stage.game
    if not is_mature(stage.content):
        raise Refused("Bonds belong to a mature story: leave bond out.")
    if game.fight is not None:
        raise Refused("Not in a fight: bonds move once it is over.")
    them, who = _hero(stage, hero), _courted(stage, person)
    if to not in BONDS:
        raise Refused(f"to is {', '.join(BONDS[:-1])} or {BONDS[-1]}.")
    if who.zone != them.zone or who.status != "here" or them.status != "here":
        raise Refused(f"{who.name} and {them.name} are not in the same place: a bond moves face to face.")
    now = bond_of(game, hero, person)
    step = BONDS.index(to) - BONDS.index(now)
    if step == 0:
        raise Refused(f"{who.name} is {now} with {them.name} already: leave bond out.")
    if abs(step) > 1:
        nearer = BONDS[BONDS.index(now) + (1 if step > 0 else -1)]
        raise Refused(f"A bond moves one step at a time: {who.name} is {_as(now)} to {them.name}; use {nearer}.")
    if step > 0:
        refuse_if(romance_pace.why_not(game, stage.content, hero, person, to, talking))
        romance_pace.moved_up(game, hero, person, talking)
    set_bond(game, hero, person, to)
    note = _note(who.name, them.name, to, step > 0)
    stage.record("state", what="bond", hero=hero, person=person, bond=to, notes=[note])


def _as(level: str) -> str:
    return "a stranger" if level == BONDS[0] else level


def _note(person: str, hero: str, to: str, up: bool) -> str:
    if not up:
        return f"{person} cools toward {hero}"
    if to == "lover":
        return f"{person} and {hero} are lovers"
    return f"{person} grows close to {hero}" if to == "close" else f"{person} warms to {hero}"


def _hero(stage, hero: str):
    fig = stage.game.figures.get(str(hero))
    if fig is None or fig.side != "hero":
        raise Refused(NOT_A_HERO.format(id=hero))
    return fig


def _courted(stage, person: str):
    fig = stage.game.figures.get(str(person))
    if fig is None:
        raise Refused(f"'{person}' is not on the BOARD: person is the id of someone with a romance.")
    if romance_of(stage.content, fig.id) is None:
        raise Refused(f"{fig.name} has no romance in this story: only a person with one (THE ROMANCES) has a bond.")
    return fig


def open_interlude(stage, hero: str, people: list, card: str | None) -> None:
    game = stage.game
    if not is_mature(stage.content):
        raise Refused("An interlude belongs to a mature story: leave interlude out.")
    if game.fight is not None:
        raise Refused(IN_A_FIGHT)
    if game.interlude:
        raise Refused("An interlude is open already.")
    them = _hero(stage, hero)
    for fig in people:
        _intimate(stage, them, fig)
    chosen = card or romance_of(stage.content, people[0].id).get("card")
    known = cards(stage.content)
    if chosen not in known:
        raise Refused(f"There is no interlude card {chosen!r}: use {' or '.join(known)}.")
    game.interlude = {"hero": them.id, "with": [fig.id for fig in people], "card": chosen}
    stage.record("state", what="interlude", on=True, hero=them.id, people=[f.id for f in people], card=chosen)


def _intimate(stage, them, fig) -> None:
    if fig.side == "hero":
        raise Refused(f"{fig.name} is a hero: their player plays them; an interlude is with people of the story.")
    _courted(stage, fig.id)
    now = bond_of(stage.game, them.id, fig.id)
    if now not in INTERLUDE:
        raise Refused(f"{fig.name} is only {_as(now)} with {them.name}: an interlude needs lover (bond first).")


def close_interlude(stage) -> None:
    if not stage.game.interlude:
        return
    stage.game.interlude = None
    stage.record("state", what="interlude", on=False)
