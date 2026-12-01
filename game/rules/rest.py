"""Rests (SRD 5.2.1, docs/heroes.md sections 3 and 5): a short rest (an hour) and a long rest (a night).

    refusal(game, content, kind) -> str | None      why the party cannot rest now
    begin(game, content, kind) -> {hero: [words]}   the rest begins: the uses it gives back are given at once
                                                    (the spells' too: game/rules/spell_rest.py, its words)
    restore(game, told)                             a long rest's hit points, one hero at a time: `told(fig, gained,
                                                    rose)` the moment each has them
    hit_die(game, content, fig, rng) -> dict | str  during a short rest: one Hit Die spent, the die + the
                                                    Constitution modifier (1 at least) back; {"roll", "healed"}
    end(game) -> bool                               the next thing anyone does ends the rest; True when one ended

Not in a fight, nor while a foe that noticed the party stands on the zone. A long rest only where the zone allows it
(`long_rest` in the zone file), and one a day (the book: 16 hours between two): with no clock, another long rest
waits until the party has fought or travelled to another zone (Game.rested). A short rest gives back the features
that come back on one (Second Wind's one use, Action Surge, Channel Divinity's one use); while it lasts each hero
may spend Hit Dice. A long rest gives back all
hit points, all Hit Dice, every feature and the spells' uses a day; a hero who was down stands. A Bardic Inspiration
die lasts an hour at most: any rest ends it.
"""

import copy

from game.content.model import Content
from game.rules import features, spell_rest, watch
from game.rules.board import in_zone, standing
from game.rules.dice import roll as roll_dice
from game.rules.sheet import hit_dice, mod
from game.state.model import Figure, Game

KINDS = ("short", "long")


def sheet_of(game: Game, content: Content, fig: Figure) -> dict | None:
    """The hero's sheet in the game (a copy of the content's for a game made before sheets), or None."""
    if fig.id not in game.sheets and fig.id in content.heroes:
        game.sheets[fig.id] = copy.deepcopy(content.heroes[fig.id])
    return game.sheets.get(fig.id)


def refusal(game: Game, content: Content, kind: str) -> str | None:
    if kind not in KINDS:
        return "A rest is short or long."
    if game.fight is not None:
        return "Not in a fight: rest once it is over."
    if _foe_about(game):
        return "A foe has seen the party: nobody rests while it is about."
    zone = content.zones.get(game.zone)
    if kind == "long" and not (zone and zone.long_rest):
        return f"There is no safe place for a long rest in {zone.name if zone else game.zone}."
    if game.rest == kind:
        return f"The party is already taking a {kind} rest."
    if kind == "long" and game.rested:
        return "The party has only just rested."
    return None


def _foe_about(game: Game) -> bool:
    foes = (f for f in in_zone(game, game.zone) if f.side == "foe" and standing(f))
    return any(watch.key_of(f) in game.noticed for f in foes)


def begin(game: Game, content: Content, kind: str) -> dict[str, list[str]]:
    """The rest begins: the uses a rest gives back; a long rest also the Hit Dice, the spell slots and the spells'
    uses a day (its hit points are restore's, one hero at a time); the spells whose time is up end. Returns the words
    of what the spells' features did ({hero id: [words]}: Arcane Recovery)."""
    game.rest = kind
    game.rested = game.rested or kind == "long"
    for fig in game.heroes():
        fig.inspired = 0
        sheet = sheet_of(game, content, fig)
        if sheet is not None:
            features.back(content, sheet, kind)
        if kind == "long":
            fig.used = {}
            if sheet is not None:
                sheet.setdefault("spent", {})["hit_dice"] = 0
    return spell_rest.on_rest(game, content, kind)


def restore(game: Game, told=None) -> None:
    """A long rest's hit points: every hero to its maximum, a hero who was down stands; `told(fig, gained, rose)`
    the moment each one has them (the next is not healed yet)."""
    for fig in game.heroes():
        before, rose = max(0, fig.hp), fig.down
        fig.hp = fig.max_hp
        fig.down = False
        if told is not None and (fig.hp > before or rose):
            told(fig, fig.hp - before, rose)


def hit_die(game: Game, content: Content, fig: Figure, rng=None):
    if game.rest != "short":
        return "Hit Dice are spent during a short rest."
    sheet = sheet_of(game, content, fig)
    if sheet is None:
        return f"{fig.name} has no Hit Dice."
    dice = hit_dice(sheet, content)
    if dice["left"] <= 0:
        return f"{fig.name} has no Hit Dice left: they come back with a long rest."
    if fig.hp >= fig.max_hp:
        return f"{fig.name} is not hurt."
    con = mod(sheet["abilities"]["con"])
    rolled = roll_dice(f"1d{dice['die']}{con:+d}" if con else f"1d{dice['die']}", rng)
    gained = max(1, rolled["total"])
    spent = sheet.setdefault("spent", {})
    spent["hit_dice"] = int(spent.get("hit_dice", 0)) + 1
    before = fig.hp
    fig.hp = min(fig.max_hp, fig.hp + gained)
    return {"roll": {**rolled, "total": gained}, "healed": fig.hp - before}


def end(game: Game) -> bool:
    if game.rest is None:
        return False
    game.rest = None
    return True
