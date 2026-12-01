"""`sheet <world>`: one HTML page of every track of the sheet, each with a player control for the owner's ear
(recordings/music/<world>/sheet.html; the tracks are linked from music/, not copied), its folder, where it stands
and the words it was or will be made from (an adopted track's from the archive's index). The page plays nothing by
itself: no autoplay, no script, nothing loaded before a control is pressed. Free.

    run_sheet(deps, world) -> 0
"""

import html
from functools import partial

from tools.music import archive, sheet_file, wants
from tools.music import tries as tries_file
from tools.music.plan import track_line
from tools.music.roots import relative
from tools.music.status import status

escape = partial(html.escape, quote=False)  # text, not an attribute

HONEST = (
    "Nobody on this project can hear. Every choice on this page (which old track a place takes, the words of each "
    "track still to make, the levels the page plays them at) was made from each track's recorded place, mood and "
    "prompt, never by ear: the owner's ear decides."
)
STYLE = """
body { margin: 0; padding: 16px; background: #1c1916; color: #eee3cf; font: 14px/1.4 system-ui, sans-serif; }
h1 { font-size: 18px; margin: 0 0 4px; }
.honest { background: #3a2a1a; padding: 8px 12px; border-radius: 6px; max-width: 900px; }
.track { background: #26211c; border-radius: 6px; padding: 8px 12px; margin: 10px 0; max-width: 900px; }
.track b { font-size: 15px; }
.track p { margin: 4px 0; font-size: 12px; color: #cdbf9f; }
.state { font: 11px ui-monospace, monospace; color: #b9a98c; }
audio { width: 100%; max-width: 520px; margin-top: 4px; }
"""


def run_sheet(deps, world: str) -> int:
    roots = deps.roots
    sheet = sheet_file.load(roots, world)
    tries = tries_file.load(roots, world)
    out = roots.page(world)
    out.parent.mkdir(parents=True, exist_ok=True)
    asked = wants.asked(roots, world)
    blocks = [_block(roots, sheet, track, tries, asked, out) for track in sheet.tracks.values()]
    title = html.escape(world)
    page = (
        f'<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8" />\n<title>{title} music</title>\n'
        f"<style>{STYLE}</style>\n</head>\n<body>\n<h1>The music of {title}</h1>\n"
        f'<p class="honest">{escape(HONEST)}</p>\n<p class="state">The tone: {escape(sheet.tone)}</p>\n'
        + "\n".join(blocks)
        + "\n</body>\n</html>\n"
    )
    out.write_text(page)
    deps.say(f"The music of {world}: {out}")
    return 0


def _words(roots, sheet, track, state) -> str:
    if track.source and state.path is not None and state.word == "adopted":
        source = archive.source_file(roots, track)
        return f"The old game made it from: {archive.recorded_prompt(roots, source) or '(no prompt recorded)'}"
    if track.source:
        return f"To be taken from the archive's {track.source}."
    return f"The words sent: {sheet_file.text_of(sheet, track)}"


def _block(roots, sheet, track, tries, asked, out) -> str:
    state = status(roots, track, tries)
    line, _state = track_line(roots, track, tries, asked)
    player = ""
    if state.word in ("adopted", "made"):
        link = html.escape(relative(state.path, out.parent))
        player = f'\n<audio controls preload="none" src="{link}"></audio>'
    return (
        f'<div class="track"><b>{html.escape(track.id)}</b> {html.escape(track.kind)}, '
        f"{html.escape(track.folder)}{player}\n<p>{escape(_words(roots, sheet, track, state))}</p>"
        f'<p class="state">{escape(line.strip())}</p></div>'
    )
