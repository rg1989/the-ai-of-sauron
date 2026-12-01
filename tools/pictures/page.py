"""`sheet <world> [<card id>...]`: one HTML page of the sheet's cards, each painted card's picture with its kind,
aspect and text, for the owner's look (recordings/pictures/<world>/sheet.html; the pictures are linked from art/,
not copied). A card not painted yet is named without a picture. Free.

    run_sheet(deps, world, ids) -> 0
"""

import html

from tools.figures.roots import relative
from tools.pictures import places, sheet_file
from tools.pictures.plan import card_line, read_state

STYLE = """
body { margin: 0; padding: 16px; background: #1c1916; color: #eee3cf; font: 14px/1.4 system-ui, sans-serif; }
h1 { font-size: 18px; margin: 0 0 4px; }
.row { display: flex; flex-wrap: wrap; gap: 16px; margin-top: 12px; }
figure { margin: 0; width: 520px; max-width: 100%; background: #26211c; border-radius: 6px; padding: 8px; }
figure img { width: 100%; border-radius: 4px; background: #ccc; }
figure .none { height: 200px; display: flex; align-items: center; justify-content: center; color: #b9a98c; }
figcaption b { display: block; font-size: 15px; margin: 6px 0 2px; }
figcaption p { margin: 4px 0; font-size: 12px; color: #cdbf9f; }
.state { font: 11px ui-monospace, monospace; color: #b9a98c; }
"""


def run_sheet(deps, world: str, ids: list[str]) -> int:
    pictures = sheet_file.load(deps.roots, world)
    cards = sheet_file.pick(pictures, ids)
    out = places.page(deps.roots, world)
    out.parent.mkdir(parents=True, exist_ok=True)
    state = read_state(deps.roots, world)
    figures = [_figure(deps.roots, pictures, card, state, out) for card in cards]
    title = html.escape(world)
    page = (
        f'<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8" />\n<title>{title} pictures</title>\n'
        f"<style>{STYLE}</style>\n</head>\n<body>\n<h1>The pictures of {title}</h1>\n"
        f'<p class="state">{html.escape(pictures.style)}</p>\n<div class="row">\n'
        + "\n".join(figures)
        + "\n</div>\n</body>\n</html>\n"
    )
    out.write_text(page)
    deps.say(f"The pictures of {world}: {out}")
    return 0


def _figure(roots, pictures, card, state: dict, out) -> str:
    path = places.painted(roots, pictures, card)
    if path:
        link = html.escape(relative(path, out.parent))
        picture = f'<img src="{link}" alt="{html.escape(card.id)}" />'
    else:
        picture = '<div class="none">not painted</div>'
    line, _todo = card_line(roots, pictures, card, state)
    return (
        f"<figure>\n{picture}\n<figcaption><b>{html.escape(card.id)}</b>"
        f'<p>{html.escape(card.text)}</p><p class="state">{html.escape(line.strip())}</p></figcaption>\n</figure>'
    )
