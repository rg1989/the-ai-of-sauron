"""The snapshot's `mature` block (docs/contracts.md section 2): None in the menu and in an act with no rating, else
the act's notice and agreement, the heat level and the levels, who agreed (player ids), the bonds that are not
stranger (person id -> hero id -> bond) and the interlude open now, its card a URL under /art/. While an interlude
is open its music is the romance theme (`music_scene`), as a cutscene's own track is.

    mature_block(game, content) -> dict | None
    with_interlude_music(game, content, music) -> music   the music block, its music_scene the theme in an interlude
"""

from game.content.mature import AGREEMENT, NOTICE, RATING, card_file, is_mature
from game.content.model import Content
from game.rules import style
from game.state.model import Game
from game.state.romance import HEATS

ROMANCE_THEME = {"place": "themes", "mood": "romance"}  # music/themes/romance/


def mature_block(game: Game, content: Content) -> dict | None:
    if game.phase == "menu" or not is_mature(content):
        return None
    return {
        "rating": RATING,
        "notice": NOTICE,
        "agreement": AGREEMENT,
        "heat": style.heat(game, content),  # the adult slider's Veiled or Explicit (game/rules/style.py)
        "heats": [{"id": heat.id, "name": heat.name, "about": heat.about} for heat in HEATS],
        "agreed": list(game.agreed),
        "bonds": {person: dict(heroes) for person, heroes in game.bonds.items()},
        "interlude": _interlude(game, content),
    }


def _interlude(game: Game, content: Content) -> dict | None:
    shown = game.interlude
    if not shown:
        return None
    card = f"/{card_file(content.act.id, shown['card'])}"
    return {"hero": shown["hero"], "with": list(shown["with"]), "card": card}


def with_interlude_music(game: Game, content: Content, music: dict) -> dict:
    if game.phase == "menu" or not game.interlude or not is_mature(content):
        return music
    return {**music, "music_scene": dict(ROMANCE_THEME)}
