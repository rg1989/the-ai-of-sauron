"""`adopt <world> [<id>...]`: copies every track the sheet takes `from` the old game's archive (or the ones named)
unchanged, under the archive's own file name, into the folder the sheet files it in (music/<folder>/), and adds its
line to the credits file. A track adopted before is left alone. Free: it sends nothing; the archive is only read.

    run_adopt(deps, world, ids) -> exit code (1 when a track could not be adopted; the others went on)
"""

import shutil

from tools.music import archive, credits, sheet_file
from tools.music.sheet_file import MusicError


def run_adopt(deps, world: str, ids: list[str]) -> int:
    sheet = sheet_file.load(deps.roots, world)
    tracks = sheet_file.pick(sheet, ids)
    if ids:
        made = [track.id for track in tracks if not track.source]
        if made:
            raise MusicError(f"{', '.join(made)}: takes nothing from the archive (make it: python -m tools.music make)")
    code = 0
    for track in (track for track in tracks if track.source):
        try:
            _adopt(deps, world, track)
        except MusicError as wrong:
            deps.say(f"  {wrong}")
            code = 1
    return code


def _adopt(deps, world: str, track) -> None:
    roots = deps.roots
    source = archive.source_file(roots, track)
    target = archive.adopted_file(roots, track)
    if target.is_file():
        deps.say(f"  {track.id}: adopted before ({roots.shown(target)})")
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        part = target.with_name(target.name + ".part")
        shutil.copyfile(source, part)
        part.replace(target)
        deps.say(f"  {track.id}: copied {source.relative_to(roots.archive).as_posix()} to {roots.shown(target)}")
    old = source.relative_to(roots.archive).as_posix()
    line = (
        f"- `{roots.shown(target)}` ({world}, track {track.id}): the old project's `music/{old}`, copied unchanged "
        f"on {deps.now()[:10]}."
    )
    credits.add(roots.credits, line)
