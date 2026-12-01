"""One counted fight and a count of many (tools/odds.py), turn by turn as the table plays them: a hero's turn by
its policy (tools/odds_policy.py), a creature's turn by game/rules/tactics.py run (flee, walk, claw), then
game/rules/fight.py end_turn; the fight is over when one side has nobody standing (game/table/creatures.py
over), and game/rules/fight.py finish ends it. Dice: one random.Random per count, seeded, passed to every roll.

    play(game, content, policy, rng, max_rounds) -> Outcome
    count(content, heroes, opening, policy, fights, seed, level="story") -> Tally
A win: the fight ends with a hero standing (both thieves caught, or one caught and the other fled). A loss: every
hero down. A fight still going after `max_rounds` is counted as stalled (neither).
"""

import random
from dataclasses import dataclass

from game.content.model import Content
from game.rules import fight, tactics
from game.rules.difficulty import NEW_GAME
from game.state.model import Game
from game.table.creatures import over
from tools.odds_policy import POLICIES
from tools.odds_setup import begin, prepare

MAX_ROUNDS = 60


@dataclass(frozen=True)
class Outcome:
    won: bool | None  # None: stalled
    rounds: int
    hero_down: bool  # a hero went down at some point of the fight


@dataclass
class Tally:
    fights: int = 0
    wins: int = 0
    losses: int = 0
    stalled: int = 0
    rounds: int = 0  # summed over the fights
    downed: int = 0  # fights in which a hero went down

    def add(self, outcome: Outcome) -> None:
        self.fights += 1
        self.rounds += outcome.rounds
        self.downed += outcome.hero_down
        if outcome.won is None:
            self.stalled += 1
        elif outcome.won:
            self.wins += 1
        else:
            self.losses += 1


def play(game: Game, content: Content, policy, rng, max_rounds: int = MAX_ROUNDS) -> Outcome:
    """Play the started fight in `game` to its end; `policy(game, content, hero_id, rng)` plays a hero's turn."""
    downed = False
    while not over(game):
        if game.fight.round > max_rounds:
            return Outcome(None, game.fight.round, downed)
        me = game.figures[game.fight.current]
        if me.side == "hero":
            policy(game, content, me.id, rng)
        else:
            tactics.run(game, content, me.id, rng)
        downed = downed or any(h.down for h in game.heroes())
        if over(game) or fight.end_turn(game) is None:
            break
    won = bool(fight.heroes_left(game))
    rounds = game.fight.round
    fight.finish(game)
    return Outcome(won, rounds, downed)


def count(content: Content, heroes, opening: str, policy: str, fights: int, seed, level: str = NEW_GAME) -> Tally:
    """Play the pie fight `fights` times from the same board at the difficulty `level`, with dice seeded by `seed`
    and this line's names (the same seed gives the same count, whatever else is counted in the run). The level is
    not in the seed: every level rolls the same dice, so two levels differ only by the level."""
    ready = prepare(content, tuple(heroes), opening, level)
    rng = random.Random(f"{seed}/{'+'.join(heroes)}/{opening}/{policy}")
    tally = Tally()
    for _ in range(fights):
        tally.add(play(begin(content, ready, rng), content, POLICIES[policy], rng))
    return tally
