"""The commands of `python -m tools.figures` (README.md beside this file).

main(argv, deps=None) -> exit code: 0 done, 1 a figure stopped (the others went on), 2 refused or wrong
"""

import argparse
from pathlib import Path

from tools.figures.adopt import run_adopt
from tools.figures.casting import CastingError
from tools.figures.deps import Deps
from tools.figures.face import run_face
from tools.figures.model import run_model
from tools.figures.money import Refused
from tools.figures.paint import run_paint
from tools.figures.plan import run_plan
from tools.figures.prop import run_prop
from tools.figures.roots import Roots
from tools.figures.sheet import run_sheet
from tools.figures.shrink import run_shrink


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise CastingError(f"{message} (python -m tools.figures --help)")


def parser() -> argparse.ArgumentParser:
    top = _Parser(prog="python -m tools.figures", description="Make a world's figures from its casting sheet.")
    top.add_argument("--content", help="the content root (default: the repository's content/)")
    top.add_argument("--art", help="the art root (default: the repository's art/)")
    top.add_argument("--spend", help="the spend file (default: docs/spend.md)")
    top.add_argument("--recordings", help="the recordings root (default: recordings/)")
    commands = top.add_subparsers(dest="command", required=True, parser_class=_Parser)
    for name, text in (("plan", "the steps done and what the rest costs (free)"), ("sheet", "the paintings page")):
        command = commands.add_parser(name, help=text)
        command.add_argument("world")
        if name == "plan":
            command.add_argument("ids", nargs="*")
    paid = (("paint", "one Gemini picture a figure (paid)"), ("model", "Tripo's chain (paid)"))
    for name, text in (*paid, ("prop", "a prop from its words: Tripo text-to-model and the shrink (paid)")):
        command = commands.add_parser(name, help=text)
        command.add_argument("world")
        command.add_argument("ids", nargs="+")
        command.add_argument("--yes", help="the owner's words for this run")
        command.add_argument("--cap", help="credits (95) or dollars ($2.00) this run may spend")
        command.add_argument("--again", action="store_true", help="a second try of a failed step (new words)")
        command.add_argument("--job", help="the job's name in the spend file (default: '<world> figures')")
    free = (("shrink", "the rigged raw file to art/models/ (free)"), ("adopt", "the catalogue entry"))
    for name, text in (*free, ("face", "the head and shoulders of the painting for the turn strip (free)")):
        command = commands.add_parser(name, help=text)
        command.add_argument("world")
        command.add_argument("ids", nargs="+")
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
        return run_sheet(deps, args.world)
    if args.command == "shrink":
        return run_shrink(deps, args.world, args.ids)
    if args.command == "adopt":
        return run_adopt(deps, args.world, args.ids)
    if args.command == "face":
        return run_face(deps, args.world, args.ids)
    job = args.job or f"{args.world} figures"
    paid = {"paint": run_paint, "model": run_model, "prop": run_prop}[args.command]
    return paid(deps, args.world, args.ids, args.yes, args.cap, args.again, job)


def main(argv: list[str], deps: Deps | None = None) -> int:
    deps = deps or Deps.default()
    try:
        args = parser().parse_args(argv)
        deps.roots = _roots(args, deps.roots)
        return _run(args, deps)
    except (Refused, CastingError) as stop:
        deps.say(str(stop))
        return 2
