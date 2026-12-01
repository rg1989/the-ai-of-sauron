"""A mature act's bonds on the DM's BOARD (docs/notes/mature.md, point 5), so jealousy has facts to stand on.

    row_cells(game, content, fig) -> [str]   for a person in sight who has a romance, ["bond: Roman warm, Nina lover"]
                                             (the heroes whose bond is not stranger); [] for anyone else
    jealousy(game, content, others) -> [str] one JEALOUSY line for each person in sight whose `jealous_of` names
                                             someone close or lover with a hero this person is warm or more with,
                                             and whose `guards` names someone close or lover with any hero, whatever
                                             the guard feels for that hero (told once for a pair named in both)

Both are empty in an act with no rating, so its BOARD is as before word for word.
"""

from game.content.mature import romance_of
from game.content.model import Content
from game.state.model import Figure, Game
from game.state.romance import BONDS, INTIMATE, bond_of, bonds_of

TOWARD = {"warm": "is warm toward {hero}", "close": "is close to {hero}", "lover": "is {hero}'s lover"}


def row_cells(game: Game, content: Content, fig: Figure) -> list[str]:
    if romance_of(content, fig.id) is None:
        return []
    names = _names(game)
    held = [f"{names.get(hero, hero)} {bond}" for hero, bond in bonds_of(game, fig.id).items()]
    return [f"bond: {', '.join(held) if held else 'a stranger to every hero'}"]


def jealousy(game: Game, content: Content, others: list[Figure]) -> list[str]:
    lines = []
    for fig in others:
        romance = romance_of(content, fig.id)
        if romance is None:
            continue
        guarded = [one for one in romance.get("guards") or [] if one in game.figures]
        for one in guarded:
            lines += _guards(game, fig, one)
        for rival in romance.get("jealous_of") or []:
            lines += _jealous_of(game, fig, rival, skip=rival in guarded)
    return lines


def _guards(game: Game, fig: Figure, guarded_id: str) -> list[str]:
    """Jealousy for someone else's sake: any hero close to the one this person guards (Luca and Ilona)."""
    guarded = game.figures[guarded_id]
    names = _names(game)
    lines = []
    for hero, theirs in bonds_of(game, guarded_id).items():
        if theirs not in INTIMATE:
            continue
        told = TOWARD[theirs].format(hero=names.get(hero, hero))
        lines.append(
            f"JEALOUSY: {fig.name} ({fig.id}) is jealous: {guarded.name} {told}, and {guarded.name} is one "
            f"{fig.name} guards as their own."
        )
    return lines


def _jealous_of(game: Game, fig: Figure, rival_id: str, skip: bool = False) -> list[str]:
    rival = game.figures.get(rival_id)
    if rival is None or skip:
        return []
    names = _names(game)
    lines = []
    for hero, theirs in bonds_of(game, rival_id).items():
        mine = bond_of(game, hero, fig.id)
        if theirs not in INTIMATE or BONDS.index(mine) < BONDS.index("warm"):
            continue
        name = names.get(hero, hero)
        told = TOWARD[theirs].format(hero=name)
        lines.append(
            f"JEALOUSY: {fig.name} ({fig.id}) is jealous: {rival.name} {told}, and {fig.name} "
            f"{TOWARD[mine].format(hero=name)}."
        )
    return lines


def _names(game: Game) -> dict[str, str]:
    return {f.id: f.name for f in game.heroes()}
