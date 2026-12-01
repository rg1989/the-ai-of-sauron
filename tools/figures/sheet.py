"""`sheet <world>`: one HTML page of the casting sheet's paintings side by side, each with its name, look and where
it stands, for the owner's approval before any model is paid for. recordings/figures/<world>/sheet.html (the
pictures are linked from art/, not copied). Free.

    run_sheet(deps, world) -> 0
"""

import html
import json

from tools.figures import casting
from tools.figures.plan import figure_line
from tools.figures.roots import relative

STYLE = """
body { margin: 0; padding: 16px; background: #1c1916; color: #eee3cf; font: 14px/1.4 system-ui, sans-serif; }
h1 { font-size: 18px; margin: 0 0 4px; }
.row { display: flex; flex-wrap: wrap; gap: 16px; margin-top: 12px; }
figure { margin: 0; width: 300px; background: #26211c; border-radius: 6px; padding: 8px; }
figure img { width: 100%; border-radius: 4px; background: #ccc; }
figure .none { height: 400px; display: flex; align-items: center; justify-content: center; color: #b9a98c; }
figcaption b { display: block; font-size: 15px; margin: 6px 0 2px; }
figcaption p { margin: 4px 0; font-size: 12px; color: #cdbf9f; }
.state { font: 11px ui-monospace, monospace; color: #b9a98c; }
"""


def run_sheet(deps, world: str) -> int:
    sheet = casting.load(deps.roots, world)
    out = deps.roots.sheet(world)
    out.parent.mkdir(parents=True, exist_ok=True)
    path = deps.roots.catalog()
    book = json.loads(path.read_text()) if path.exists() else {}
    cards = [_card(deps.roots, sheet, figure, book, out) for figure in sheet.figures.values()]
    page = (
        f'<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8" />\n<title>{html.escape(world)} cast'
        f"</title>\n<style>{STYLE}</style>\n</head>\n<body>\n<h1>The cast of {html.escape(world)}</h1>\n"
        f'<p class="state">{html.escape(sheet.style)}</p>\n<div class="row">\n'
        + "\n".join(cards)
        + "\n</div>\n</body>\n</html>\n"
    )
    out.write_text(page)
    deps.say(f"The sheet of {world}: {out}")
    return 0


def _card(roots, sheet, figure, book: dict, out) -> str:
    painting = roots.painting(sheet.world, figure.id)
    if painting.exists():
        picture = f'<img src="{html.escape(relative(painting, out.parent))}" alt="{html.escape(figure.name)}" />'
    else:
        picture = '<div class="none">not painted</div>'
    line, _picture, _left = figure_line(roots, sheet.world, figure, book)
    clips = ", ".join(figure.clips)
    return (
        f"<figure>\n{picture}\n<figcaption><b>{html.escape(figure.name)} ({html.escape(figure.id)})</b>"
        f'<p>{html.escape(figure.look)}</p><p class="state">{figure.rig}, clips {clips}, {figure.size}, tall '
        f"{figure.tall:g}<br />{html.escape(line.strip())}</p></figcaption>\n</figure>"
    )
