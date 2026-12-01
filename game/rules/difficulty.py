"""The table's difficulty (docs/SPEC.md section 5a): one setting for the whole table, kept in the state.

Each level is one number added to a foe's to-hit bonus and to a foe's AC at the moment of a roll: story -5, easy
-2, standard 0, hard +2. A foe is a figure whose side is "foe" when it rolls or is rolled against. Heroes, friends
(the companion) and neutrals keep their numbers; so do the dice, the damage and the health. The content holds the
numbers as written (the book's); a figure's own `ac` and attacks are never changed, only read through here.

    LEVELS                      the levels in order (id, name, shift, about)
    known(level) -> bool
    about(level) -> str         the one line a screen shows under the level's name
    shift(game) -> int          the number of the game's level
    ac(game, fig) -> int        the AC a roll against `fig` must reach now
    to_hit(game, fig, attack)   the bonus `fig` rolls `attack` with now
    block(game) -> dict         the snapshot's "difficulty": {"level", "levels": [{"id", "name", "about"}]}
"""

from dataclasses import dataclass

from game.state.model import Attack, Figure, Game


@dataclass(frozen=True)
class Level:
    id: str
    name: str
    shift: int
    about: str


LEVELS = (
    Level("story", "Story", -5, "Foes are easy to hit and seldom hit you."),
    Level("easy", "Easy", -2, "Foes are a little easier than written."),
    Level("standard", "Standard", 0, "The foes as the book has them."),
    Level("hard", "Hard", 2, "Foes are harder to hit and hit more often."),
)
BY_ID = {level.id: level for level in LEVELS}
NEW_GAME = "story"  # a new game starts here (the owner's games were tuned to it)


def known(level) -> bool:
    return level in BY_ID


def about(level: str) -> str:
    return BY_ID[level].about


def shift(game: Game) -> int:
    """The number of the game's level (an unknown level counts as standard: the numbers as written)."""
    level = BY_ID.get(game.difficulty)
    return level.shift if level else 0


def ac(game: Game, fig: Figure) -> int:
    if fig.side != "foe":
        return fig.ac
    return fig.ac + shift(game)


def to_hit(game: Game, fig: Figure, attack: Attack) -> int:
    if fig.side != "foe":
        return attack.to_hit
    return attack.to_hit + shift(game)


def block(game: Game) -> dict:
    levels = [{"id": lv.id, "name": lv.name, "about": lv.about} for lv in LEVELS]
    return {"level": game.difficulty, "levels": levels}
