"""The campaigns of the story selector (docs/SPEC.md section 5b): every act of every world, each with its own content.

    library(content) -> {campaign id: Content}              a Content alone is a library of its one campaign
    listed(contents) -> [{id, name, tone, overview, cover}]   the cards in order; `cover` a URL under /art/ (None:
                                                            none); a mature act's card also `rating` and `notice`
    chosen(contents, campaign_id) -> id                     raises Refused (400) with the names for an unknown one
    of(act_id, contents) -> {id, name} | None               the snapshot's `campaign`: None in the menu

A campaign's id is its act's id (game/content/library.py load_all loads one Content a campaign, in the selector's
order: the worlds by folder name, each world's acts in order). The table holds them (Table.contents) and plays the
chosen one's (Table.content). A cover the act names must exist: the content check (game/content/check.py
cover_files) refuses a missing file.
"""

from collections.abc import Mapping

from game.content.mature import NOTICE, RATING, is_mature
from game.content.model import Content
from game.table.errors import BAD_INPUT, Refused


def library(content: Content | Mapping[str, Content]) -> dict[str, Content]:
    if isinstance(content, Content):
        return {content.act.id: content}
    return dict(content)


def listed(contents: Mapping[str, Content]) -> list[dict]:
    return [_card(content) for content in contents.values()]


def _card(content: Content) -> dict:
    act = content.act
    cover = f"/{act.cover}" if act.cover else None
    card = {"id": act.id, "name": act.name, "tone": act.tone, "overview": act.overview, "cover": cover}
    if is_mature(content):  # a story for adults says so on its card (docs/notes/mature.md)
        card |= {"rating": RATING, "notice": NOTICE}
    return card


def chosen(contents: Mapping[str, Content], campaign_id: str) -> str:
    if campaign_id not in contents:
        names = [content.act.name for content in contents.values()]
        raise Refused(BAD_INPUT, f"There is no such story. Choose {_names(names)}.")
    return campaign_id


def of(act_id: str, contents: Mapping[str, Content]) -> dict | None:
    if not act_id:
        return None
    content = contents.get(act_id)
    return {"id": act_id, "name": content.act.name if content is not None else act_id}


def _names(names: list[str]) -> str:
    if len(names) == 1:
        return names[0]
    return f"{', '.join(names[:-1])} or {names[-1]}"
