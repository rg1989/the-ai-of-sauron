"""Count the odds of the first fight: two heroes against the pie thieves Nib and Gorp in Well Lane, played many
times with the real rules code and seeded dice. No DM, no network, no screen, nothing written to disk.

    .venv/bin/python -m tools.odds                       roman+nina, both openings, both policies, 20000 fights
    .venv/bin/python -m tools.odds --opening rematch     the rematch below the well (heroes first, half health)
    .venv/bin/python -m tools.odds --all-pairs --policy plain --fights 2000
    .venv/bin/python -m tools.odds --difficulty easy      at a level of the table (default: a new game's, story)
    .venv/bin/python -m tools.odds --all-levels           every level, the three openings, plain play
    .venv/bin/python -m tools.odds --campaign the-invitation --foes henrik --all-levels
                                                          a fight of any campaign (tools/odds_campaign_table.py):
                                                          its placed foes against every pair of its ready heroes
    .venv/bin/python -m tools.odds --campaign the-invitation --foes sabine --moved --level 3 --friends luca
                                                          her crypt fight for level-3 heroes with Luca beside them
                                                          (--heroes 1: every hero alone; tools/odds_party.py)

Openings (tools/odds_setup.py): saw (the thieves see a hero walk up and act first), blow (a hero's blow opens the
fight and that hero acts first), rematch; "both" is saw and blow, "all" adds the rematch. Policies
(tools/odds_policy.py): plain (the nearest thief, the first attack that reaches) and best (spells). Each line:
the win rate, the mean rounds, how often a hero went down at all; with --all-pairs also the worst line and the
median (with --all-levels, one summary a level).

The thieves' numbers are the book's (the act and the kobold kind); the level (game/rules/difficulty.py) moves a
foe's AC and to-hit at each roll. The header names the numbers as written and the level's, and each line its level.
"""

import argparse
import sys
from itertools import combinations

from game.rules.difficulty import BY_ID, LEVELS, NEW_GAME
from tools.odds_campaign_table import run_campaign
from tools.odds_fight import count
from tools.odds_setup import OPENINGS, THIEVES, content_of
from tools.odds_table import HEAD, foes_text, line, moved_text, summary

OPENING_SETS = {"both": ("saw", "blow"), "all": OPENINGS} | {o: (o,) for o in OPENINGS}
POLICY_SETS = {"both": ("plain", "best"), "plain": ("plain",), "best": ("best",)}
FIGHTS = 20000


def main(argv=None, out=None) -> int:
    out = out or sys.stdout
    args = _parser().parse_args(argv)
    if args.campaign:
        return run_campaign(args, out)
    args.fights = args.fights or FIGHTS
    content = content_of(args.content)
    pairs = _pairs(content, args)
    levels = [level.id for level in LEVELS] if args.all_levels else [args.difficulty]
    openings = OPENING_SETS[args.opening or ("all" if args.all_levels else "both")]
    policies = POLICY_SETS[args.policy or ("plain" if args.all_levels else "both")]
    print(foes_text(content.act.people, THIEVES, "thieves"), file=out)
    for level in levels:
        print(moved_text(content.act.people, THIEVES, level), file=out)
    print(f"{args.fights} fights a line, seed {args.seed}", file=out)
    print(HEAD, file=out)
    for level in levels:
        rates = []
        for pair in pairs:
            for opening in openings:
                for policy in policies:
                    tally = count(content, pair, opening, policy, args.fights, args.seed, level)
                    rates.append((tally.wins / tally.fights, "+".join(pair), opening, policy))
                    print(line(level, pair, opening, policy, tally), file=out, flush=True)
        if len(rates) > 1 and args.all_pairs:
            print(f"{level}: {summary(rates)}", file=out)
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m tools.odds", description="Count the odds of the pie fight.")
    parser.add_argument("--fights", type=int, help=f"fights a line (default {FIGHTS}; with --campaign 2000)")
    parser.add_argument("--seed", default="1", help="the dice seed (default 1)")
    parser.add_argument(
        "--heroes",
        help="two hero ids, seat 1 first (default roman,nina); with --campaign one or two ids, or a number of heroes "
        "(1: every hero alone; default every pair)",
    )
    parser.add_argument("--campaign", help="an act id: count a fight of that campaign (with --foes)")
    parser.add_argument("--foes", help="with --campaign: the act's people who fight, figure ids, the first placed")
    parser.add_argument("--level", type=int, default=1, help="with --campaign: the heroes' level (default 1)")
    parser.add_argument("--friends", help="with --campaign: the act's people who follow the party and fight beside it")
    parser.add_argument("--moved", action="store_true", help="with --campaign: the foes where their story moves are")
    parser.add_argument("--all-pairs", action="store_true", help="every pair of the act's ready heroes")
    parser.add_argument("--opening", choices=tuple(OPENING_SETS), help="default both (all with --all-levels)")
    parser.add_argument("--policy", choices=tuple(POLICY_SETS), help="default both (plain with --all-levels)")
    parser.add_argument("--difficulty", choices=tuple(BY_ID), default=NEW_GAME, help=f"default {NEW_GAME}")
    parser.add_argument("--all-levels", action="store_true", help="every level (the three openings, plain play)")
    parser.add_argument("--content", default=None, help="the content folder (default: the repository's)")
    return parser


def _pairs(content, args) -> list[tuple[str, str]]:
    if args.all_pairs:
        return list(combinations(content.act.ready_heroes, 2))
    heroes = args.heroes or "roman,nina"
    pair = tuple(h.strip() for h in heroes.split(","))
    if len(pair) != 2 or any(h not in content.heroes for h in pair):
        raise SystemExit(f"--heroes takes two hero ids of content/heroes, not {heroes!r}")
    return [pair]


if __name__ == "__main__":
    sys.exit(main())
