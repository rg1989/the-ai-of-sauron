"""The check of what the menu and the HUD show of a campaign (docs/SPEC.md section 5b): the story card's cover and
the ready heroes' portraits. Every act names a cover that exists (`new world` and `new act` leave it to fill in);
every ready hero has a portrait file: the `portrait` its sheet names (content/heroes/<id>.json), else
art/portraits/runaway-bestiary/<id>.jpg (game/content/model.py portrait_of).

    problems(content, art_root) -> [problem]
    cover_files(content, art_root) -> [problem]
    portrait_files(content, art_root) -> [problem]
"""

from pathlib import Path

from game.content.model import Content, portrait_of


def problems(content: Content, art_root) -> list[str]:
    return cover_files(content, art_root) + portrait_files(content, art_root)


def cover_files(content: Content, art_root) -> list[str]:
    act = content.act
    cover = act.cover
    if not cover:
        return [f"act {act.id}: no cover: name the story card's painting (a file under art/)"]
    if not (Path(art_root) / cover).is_file():
        return [f"act {act.id}: cover {cover} is missing"]
    return []


def portrait_files(content: Content, art_root) -> list[str]:
    out = []
    for hero in content.act.ready_heroes:
        own = (content.heroes.get(hero) or {}).get("portrait")
        if own is not None and not (isinstance(own, str) and own):
            out.append(f"hero {hero}: portrait is a file under the project root (art/portraits/...), not {own!r}")
            continue
        picture = portrait_of(content, hero)
        if not (Path(art_root) / picture).is_file():
            out.append(f"hero {hero}: portrait {picture} is missing")
    return out
