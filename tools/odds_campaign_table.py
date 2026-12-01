"""`python -m tools.odds --campaign <act> --foes <id,...>`: the table of a fight of any campaign
(tools/odds_campaign.py), in the pie fight's form. Defaults that differ from the pie fight's: every pair of the
act's ready heroes (unless --heroes names a party or a number of heroes: tools/odds_party.py), both openings
(blow, saw) and both policies at every level, and 2000 fights a line (as the first slice's builder counted the
lych-gate). With more than one pair, each level, opening and policy ends in a summary line: "<level> <opening>
<policy>: worst line: ...; median line ...".

    run_campaign(args, out) -> 0
"""

from game.rules.difficulty import LEVELS
from tools.odds_campaign import OPENINGS, campaign_of, count_campaign
from tools.odds_party import TODAY, Party, parties
from tools.odds_party import text as party_text
from tools.odds_table import HEAD, foes_text, line, moved_text, summary

FIGHTS = 2000
OPENING_SETS = {"both": OPENINGS, "all": OPENINGS, "blow": ("blow",), "saw": ("saw",)}
POLICY_SETS = {"both": ("plain", "best"), "plain": ("plain",), "best": ("best",)}


def run_campaign(args, out) -> int:
    content = campaign_of(args.content, args.campaign)
    foes = tuple(f.strip() for f in (args.foes or "").split(",") if f.strip())
    if not foes:
        raise SystemExit("--campaign needs --foes <figure id,...>: the act's people who fight")
    if (args.opening or "both") not in OPENING_SETS:
        raise SystemExit(f"--campaign counts the openings {', '.join(OPENINGS)} (or both), not {args.opening!r}")
    pairs = parties(content, args.heroes)
    friends = tuple(f.strip() for f in (getattr(args, "friends", None) or "").split(",") if f.strip())
    party = Party(getattr(args, "level", 1) or 1, friends, bool(getattr(args, "moved", False)))
    levels = [level.id for level in LEVELS] if args.all_levels else [args.difficulty]
    fights = args.fights or FIGHTS
    people = content.act.people
    print(foes_text(people, foes, "foes"), file=out)
    for level in levels:
        print(moved_text(people, foes, level), file=out)
    if party != TODAY:  # the default party (level 1, nobody else, the foes where the act puts them) as before
        print(party_text(party), file=out)
    print(f"{fights} fights a line, seed {args.seed}", file=out)
    print(HEAD, file=out)
    for level in levels:
        for opening in OPENING_SETS[args.opening or "both"]:
            for policy in POLICY_SETS[args.policy or "both"]:
                _block(content, pairs, foes, (level, opening, policy), fights, args.seed, out, party)
    return 0


def _block(content, pairs, foes, way, fights: int, seed, out, party=TODAY) -> None:
    level, opening, policy = way
    rates = []
    for pair in pairs:
        tally = count_campaign(content, pair, foes, opening, policy, fights, seed, level, party)
        rates.append((tally.wins / tally.fights, "+".join(pair), opening, policy))
        print(line(level, pair, opening, policy, tally), file=out, flush=True)
    if len(rates) > 1:
        print(f"{level} {opening} {policy}: {summary(rates)}", file=out, flush=True)
