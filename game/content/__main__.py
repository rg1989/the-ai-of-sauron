"""The content tools (docs/SPEC.md section 12):

    uv run python -m game.content check                        every loose end of every campaign; exit 1 if any
    uv run python -m game.content new item <id>                an item of the shared catalogue
    uv run python -m game.content new person|zone <id> [--world W] [--act A]   into an act (default: the first
                                                               world, or the world of --act; that world's first act)
    uv run python -m game.content new world <id> [--act A] [--zone Z]   a world, its act (default <id>-act-1) and
                                                               its start zone (default <id>-start)
    uv run python -m game.content new act <id> [--world W]     an act of the world (default: the first world)

Options: --content DIR (default: the config's content folder), --art DIR (the folder holding art/ and data/,
default: the config's root). Every problem the check prints names its campaign (game/content/library.py). `new`
writes (game/content/writers.py, game/content/new_world.py) and runs the check: an entry that passes says so;
otherwise the problems that name it (for a world or an act: the problems of its campaign) are what to fill in.
"""

import argparse
import sys
from pathlib import Path

from game.config import Config
from game.content.library import check_all, load_all
from game.content.new_world import new_act, new_world
from game.content.writers import WRITERS

KINDS = ("item", "person", "zone", "world", "act")


def main(argv=None, out=sys.stdout) -> int:
    args = _parser().parse_args(argv)
    config = Config.from_env()
    content_dir = Path(args.content or config.content)
    art = Path(args.art or config.root)
    if args.command == "check":
        return run_check(content_dir, art, out)
    if args.kind not in KINDS or not args.id:
        print(f"usage: python -m game.content new {'|'.join(KINDS)} <id> [--world W] [--act A] [--zone Z]", file=out)
        return 2
    return run_new(content_dir, art, args, out)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m game.content")
    parser.add_argument("--content", help="the content folder")
    parser.add_argument("--art", help="the folder that holds art/ and data/")
    parser.add_argument("--world", help="new person|zone|act: the world to write into (default: the first)")
    parser.add_argument("--act", help="new person|zone: the act to write into; new world: the id of its act")
    parser.add_argument("--zone", help="new world: the id of its start zone")
    parser.add_argument("command", choices=("check", "new"))
    parser.add_argument("kind", nargs="?")
    parser.add_argument("id", nargs="?")
    return parser


def problems_of(content_dir: Path, art: Path) -> list[str]:
    contents, problems = load_all(content_dir)
    return problems + check_all(contents, art)


def run_check(content_dir: Path, art: Path, out) -> int:
    problems = problems_of(content_dir, art)
    for problem in problems:
        print(f"- {problem}", file=out)
    print(f"{len(problems)} problems." if problems else "The content is sound.", file=out)
    return 1 if problems else 0


def run_new(content_dir: Path, art: Path, args, out) -> int:
    try:
        path = _write(content_dir, args)
    except ValueError as taken:
        print(str(taken), file=out)
        return 1
    print(f"Wrote the {args.kind} {args.id} into {path}.", file=out)
    mine = [p for p in problems_of(content_dir, art) if _names_it(p, args)]
    if not mine:
        print("It passes the content check.", file=out)
        return 0
    print("Fill in:", file=out)
    for problem in mine:
        print(f"- {problem}", file=out)
    return 0


def _write(content_dir: Path, args) -> Path:
    if args.kind == "world":
        return new_world(content_dir, args.id, args.act, args.zone)
    if args.kind == "act":
        return new_act(content_dir, args.id, args.world)
    return WRITERS[args.kind](content_dir, args.id, args.world, args.act)


def _names_it(problem: str, args) -> bool:
    """A problem of the new entry: for a world or an act, any problem of its campaign."""
    if args.kind == "world":
        return problem.startswith(f"{args.act or f'{args.id}-act-1'}: ")
    if args.kind == "act":
        return problem.startswith(f"{args.id}: ")
    return args.id in problem


if __name__ == "__main__":
    sys.exit(main())
