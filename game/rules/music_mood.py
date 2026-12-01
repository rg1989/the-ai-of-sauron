"""The music of the state of play: one word in the snapshot (docs/contracts.md section 2, docs/SPEC.md section 9).

    explore   nothing below
    danger    outside a fight, a foe (the red ring) stands where the party sees it: the snapshot's own rule of
              who is in sight (game/rules/sight.py in_sight), so a foe the heroes cannot see does not count
    fight     a fight is on
    boss      a fight whose order holds a person the act marks "boss": true

The page picks the track for the word (web/js/play/music-choice.js) and holds a higher word a few game events
before it follows it down (web/js/play/music-mood.js). `music_scene` is the track a cutscene names
(`"music": {"place", "mood"}`) while that cutscene plays, else None.

    block(game, content, shown) -> {"music": word | None, "music_scene": {"place", "mood"} | None}
        shown: the ids of the figures in sight (the snapshot's own set); the menu has no word
"""

EXPLORE, DANGER, FIGHT, BOSS = "explore", "danger", "fight", "boss"


def block(game, content, shown) -> dict:
    if game.phase == "menu":
        return {"music": None, "music_scene": None}
    return {"music": word(game, content, shown), "music_scene": scene_music(game, content)}


def word(game, content, shown) -> str:
    if game.fight is not None:
        return BOSS if _boss_in(game.fight.order, content.act.people) else FIGHT
    if any(_foe_in_sight(game.figures.get(fid)) for fid in shown):
        return DANGER
    return EXPLORE


def _boss_in(order, people: dict) -> bool:
    return any(getattr(people.get(fid), "boss", False) for fid in order)


def _foe_in_sight(fig) -> bool:
    return fig is not None and fig.side == "foe" and fig.status == "here"


def scene_music(game, content) -> dict | None:
    if not game.cutscene:
        return None
    scene = next((cs for cs in content.act.cutscenes if cs.id == game.cutscene), None)
    music = scene.music if scene else {}
    if not (isinstance(music.get("place"), str) and isinstance(music.get("mood"), str)):
        return None
    return {"place": music["place"], "mood": music["mood"]}
