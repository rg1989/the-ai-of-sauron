"""The mature setting's state (docs/notes/mature.md): the heat level of the table's intimate scenes and the bond of
each hero with each person who can be courted. Pure functions over the Game.

    HEATS                                the levels in order: veiled (the default), explicit (id, name, about)
    known_heat(level) -> bool;  heat_name(level) -> "Veiled"
    BONDS                                stranger, warm, close, lover (one step at a time: game/table/stage_romance.py)
    INTIMATE                             the bonds that make others jealous: close, lover
    INTERLUDE                            the bond an interlude needs: lover
    LIMITS                               a romance's `limit`, as far as its bond goes: warm, close
    bond_of(game, hero, person) -> bond  "stranger" when the state keeps none
    set_bond(game, hero, person, bond)   "stranger" forgets the bond
    bonds_of(game, person) -> {hero: bond}
"""

from dataclasses import dataclass

from game.state.model import Game


@dataclass(frozen=True)
class Heat:
    id: str
    name: str
    about: str


HEATS = (
    Heat("veiled", "Veiled", "Desire and nudity are told plainly; a scene of sex is one line, then it cuts away."),
    Heat(
        "explicit",
        "Explicit",
        "A scene of sex is played openly and at length, in plain explicit words; it never cuts away.",
    ),
)
NEW_GAME_HEAT = "veiled"
BONDS = ("stranger", "warm", "close", "lover")
INTIMATE = ("close", "lover")
INTERLUDE = ("lover",)
LIMITS = ("warm", "close")


def known_heat(level) -> bool:
    return any(heat.id == level for heat in HEATS)


def heat_name(level: str) -> str:
    return next((heat.name for heat in HEATS if heat.id == level), str(level))


def bond_of(game: Game, hero: str, person: str) -> str:
    return game.bonds.get(person, {}).get(hero, BONDS[0])


def set_bond(game: Game, hero: str, person: str, bond: str) -> None:
    kept = dict(game.bonds.get(person, {}))
    if bond == BONDS[0]:
        kept.pop(hero, None)
    else:
        kept[hero] = bond
    if kept:
        game.bonds[person] = kept
    else:
        game.bonds.pop(person, None)


def bonds_of(game: Game, person: str) -> dict[str, str]:
    return dict(game.bonds.get(person, {}))
