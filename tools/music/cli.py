"""The commands of `python -m tools.music` (README.md beside this file).

main(argv, deps=None) -> exit code: 0 done, 1 a track stopped (the others went on), 2 refused or wrong
"""

import argparse
from pathlib import Path

from tools.figures.money import Refused
from tools.music.adopt import run_adopt
from tools.music.deps import Deps
from tools.music.make import run_make
from tools.music.page import run_sheet
from tools.music.plan import run_plan
from tools.music.roots import Roots
from tools.music.sheet_file import MusicError

ROOTS = ("content", "music", "archive", "spend", "credits", "recordings")


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise MusicError(f"{message} (python -m tools.music --help)")


def parser() -> argparse.ArgumentParser:
    top = _Parser(prog="python -m tools.music", description="Make a world's soundtrack from its music sheet.")
    for name in ROOTS:
        top.add_argument(f"--{name}", help=f"the {name} root (default: the repository's)")
    commands = top.add_subparsers(dest="command", required=True, parser_class=_Parser)
    for name, text in (("plan", "what the game asks for and what is left (free)"), ("sheet", "the page (free)")):
        commands.add_parser(name, help=text).add_argument("world")
    adopt = commands.add_parser("adopt", help="copy the tracks taken from the old game's archive (free)")
    adopt.add_argument("world")
    adopt.add_argument("ids", nargs="*")
    make = commands.add_parser("make", help="one Lyria track a track of the sheet (paid)")
    make.add_argument("world")
    make.add_argument("ids", nargs="*", help="the tracks (default: every track not made yet)")
    make.add_argument("--yes", help="the owner's words for this run")
    make.add_argument("--cap", help="the dollars ($0.80) this run may spend")
    make.add_argument("--again", action="store_true", help="a second try of a track (new words)")
    make.add_argument("--job", help="the job's name in the spend file (default: '<world> music')")
    return top


def _roots(args, base: Roots) -> Roots:
    moved = {name: Path(getattr(args, name)) for name in ROOTS if getattr(args, name)}
    return Roots(**{name: moved.get(name, getattr(base, name)) for name in ROOTS})


def _run(args, deps: Deps) -> int:
    if args.command == "plan":
        return run_plan(deps, args.world)
    if args.command == "sheet":
        return run_sheet(deps, args.world)
    if args.command == "adopt":
        return run_adopt(deps, args.world, args.ids)
    job = args.job or f"{args.world} music"
    return run_make(deps, args.world, args.ids, args.yes, args.cap, args.again, job)


def main(argv: list[str], deps: Deps | None = None) -> int:
    deps = deps or Deps.default()
    try:
        args = parser().parse_args(argv)
        deps.roots = _roots(args, deps.roots)
        return _run(args, deps)
    except (Refused, MusicError) as stop:
        deps.say(str(stop))
        return 2
