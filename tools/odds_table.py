"""The table the odds tool prints (tools/odds.py), for the pie fight and for any campaign's fight alike.

HEAD                                                the column names
line(level, pair, opening, policy, tally) -> str    one counted line
summary(rates) -> "worst line: ...; median line ..."   rates: [(win rate, pair, opening, policy)]
foes_text(people, foes, label) -> "<label> as written: nib hp 5 ac 12 claws +2 1d3; ..."
moved_text(people, foes, level) -> "difficulty easy (foes -2): nib ac 10 claws +0; ..."
"""

import statistics

from game.rules.difficulty import BY_ID

HEAD = f"{'level':<8} {'heroes':<42} {'opening':<8} {'policy':<6} {'win':>7} {'rounds':>7} {'a hero down':>12}"


def line(level: str, pair, opening: str, policy: str, tally) -> str:
    win = f"{100 * tally.wins / tally.fights:.1f}%"
    rounds = f"{tally.rounds / tally.fights:.2f}"
    down = f"{100 * tally.downed / tally.fights:.1f}%"
    stalled = f"  ({tally.stalled} stalled)" if tally.stalled else ""
    return f"{level:<8} {'+'.join(pair):<42} {opening:<8} {policy:<6} {win:>7} {rounds:>7} {down:>12}{stalled}"


def summary(rates: list) -> str:
    worst = min(rates)
    median = statistics.median(r[0] for r in rates)
    return f"worst line: {worst[1]} {worst[2]} {worst[3]} {100 * worst[0]:.1f}%; median line {100 * median:.1f}%"


def foes_text(people: dict, foes, label: str) -> str:
    """The foes' numbers as written (kind and own stats together)."""
    parts = []
    for foe in foes:
        stats = people[foe].stats
        blow = stats["attacks"][0]
        parts.append(f"{foe} hp {stats['hp']} ac {stats['ac']} {blow['id']} {blow['to_hit']:+d} {blow['damage']}")
    return f"{label} as written: " + "; ".join(parts)


def moved_text(people: dict, foes, level: str) -> str:
    """The foes' AC and to-hit at a level, as a roll uses them."""
    shift = BY_ID[level].shift
    parts = []
    for foe in foes:
        stats = people[foe].stats
        blow = stats["attacks"][0]
        parts.append(f"{foe} ac {stats['ac'] + shift} {blow['id']} {blow['to_hit'] + shift:+d}")
    return f"difficulty {level} (foes {shift:+d}): " + "; ".join(parts)
