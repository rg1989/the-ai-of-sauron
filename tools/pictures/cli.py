"""The commands of `python -m tools.pictures` (README.md beside this file).

main(argv, deps=None) -> exit code: 0 done, 1 a card stopped (the others went on), 2 refused or wrong
"""

import argparse
from pathlib import Path

from tools.figures.deps import Deps
from tools.figures.money import Refused
from tools.figures.roots import Roots
from tools.pictures.page import run_sheet
from tools.pictures.paint import run_paint
from tools.pictures.plan import run_plan
from tools.pictures.sheet_file import PicturesError


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise PicturesError(f"{message} (python -m tools.pictures --help)")


def parser() -> argparse.ArgumentParser:
    top = _Parser(prog="python -m tools.pictures", description="Paint a world's pictures from its picture sheet.")
    top.add_argument("--content", help="the content root (default: the repository's content/)")
    top.add_argument("--art", help="the art root (default: the repository's art/)")
    top.add_argument("--spend", help="the spend file (default: docs/spend.md)")
    top.add_argument("--recordings", help="the recordings root (default: recordings/)")
    commands = top.add_subparsers(dest="command", required=True, parser_class=_Parser)
    for name, text in (("plan", "which cards are painted, what the rest costs (free)"), ("sheet", "the page")):
        command = commands.add_parser(name, help=text)
        command.add_argument("world")
        command.add_argument("ids", nargs="*")
    paint = commands.add_parser("paint", help="one Gemini picture a card (paid)")
    paint.add_argument("world")
    paint.add_argument("ids", nargs="*", help="the cards (default: every card not painted yet)")
    paint.add_argument("--yes", help="the owner's words for this run")
    paint.add_argument("--cap", help="the dollars ($0.30) this run may spend")
    paint.add_argument("--again", action="store_true", help="a second try of a card (new words)")
    paint.add_argument("--job", help="the job's name in the spend file (default: '<world> pictures')")
    return top


def _roots(args, base: Roots) -> Roots:
    return Roots(
        content=Path(args.content) if args.content else base.content,
        art=Path(args.art) if args.art else base.art,
        spend=Path(args.spend) if args.spend else base.spend,
        recordings=Path(args.recordings) if args.recordings else base.recordings,
    )


def _run(args, deps: Deps) -> int:
    if args.command == "plan":
        return run_plan(deps, args.world, args.ids)
    if args.command == "sheet":
        return run_sheet(deps, args.world, args.ids)
    job = args.job or f"{args.world} pictures"
    return run_paint(deps, args.world, args.ids, args.yes, args.cap, args.again, job)


def main(argv: list[str], deps: Deps | None = None) -> int:
    deps = deps or Deps.default()
    try:
        args = parser().parse_args(argv)
        deps.roots = _roots(args, deps.roots)
        return _run(args, deps)
    except (Refused, PicturesError) as stop:
        deps.say(str(stop))
        return 2
