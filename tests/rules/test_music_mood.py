"""The snapshot's music word (game/rules/music_mood.py; docs/contracts.md section 2): explore; danger while,
outside a fight, a foe stands where the party sees it; fight in a fight; boss in a fight that holds a person the act
marks `"boss": true`. And the track a cutscene names (`music_scene`) while it plays."""

from dataclasses import replace

from game.content.model import Cutscene
from game.rules import music_mood, sight
from game.state.model import Fight
from game.state.view import snapshot
from tests.rules.boards import content, figure, game, person, zone

OPEN = ["." * 12] * 5
ROOM = [
    "............",
    ".#####......",
    ".#...#......",
    ".#...#......",
    ".#####......",
]


def board(rows, *figures, people=(), light=6):
    z = replace(zone(rows), light=light)
    return game(list(figures)), content(z, people=people)


def word(g, c):
    return music_mood.block(g, c, sight.in_sight(g, c))["music"]


def test_with_no_foe_in_sight_the_party_explores():
    g, c = board(OPEN, figure("roman", "A1"))
    assert word(g, c) == "explore"


def test_a_foe_the_party_sees_is_danger():
    g, c = board(OPEN, figure("roman", "A1"), figure("henrik", "D1", side="foe"))
    assert word(g, c) == "danger"


def test_a_foe_out_of_the_light_does_not_count():
    g, c = board(OPEN, figure("roman", "A1"), figure("henrik", "L5", side="foe"), light=3)
    assert word(g, c) == "explore"


def test_a_foe_behind_walls_does_not_count():
    g, c = board(ROOM, figure("roman", "H3"), figure("henrik", "C3", side="foe"))
    assert "henrik" not in sight.in_sight(g, c)
    assert word(g, c) == "explore"


def test_a_neutral_or_friendly_figure_is_no_danger():
    g, c = board(
        OPEN, figure("roman", "A1"), figure("lord", "D1", side="neutral"), figure("marta", "C1", side="friend")
    )
    assert word(g, c) == "explore"


def test_a_fight_is_fight_whoever_is_in_sight():
    g, c = board(OPEN, figure("roman", "A1"), figure("henrik", "D1", side="foe"))
    g.fight = Fight(order=["henrik", "roman"])
    assert word(g, c) == "fight"


def test_a_fight_with_a_person_the_act_marks_boss_is_boss():
    sabine = replace(person("sabine", "D1"), boss=True)
    g, c = board(OPEN, figure("roman", "A1"), figure("sabine", "D1", side="foe"), people=[sabine])
    g.fight = Fight(order=["sabine", "roman"])
    assert word(g, c) == "boss"
    assert replace(person("henrik", "D1")).boss is False  # nobody is a boss unless the act says so


def test_the_boss_out_of_the_fight_leaves_it_a_plain_fight():
    sabine = replace(person("sabine", "D1"), boss=True)
    g, c = board(OPEN, figure("roman", "A1"), figure("wolf", "C1", side="foe"), people=[sabine])
    g.fight = Fight(order=["wolf", "roman"])
    assert word(g, c) == "fight"


def test_the_menu_has_no_music_word():
    g, c = board(OPEN, figure("roman", "A1"))
    g.phase = "menu"
    assert music_mood.block(g, c, set()) == {"music": None, "music_scene": None}


def scene(music):
    return Cutscene(id="the-lord", title="The lord", when={"start": True}, backdrop="art/x.jpg", lines=(), music=music)


def test_a_cutscene_that_names_its_track_gives_it_while_it_plays():
    g, c = board(OPEN, figure("roman", "A1"))
    c = replace(c, act=replace(c.act, cutscenes=(scene({"place": "themes", "mood": "lord"}),)))
    assert music_mood.block(g, c, set())["music_scene"] is None
    g.cutscene = "the-lord"
    assert music_mood.block(g, c, set())["music_scene"] == {"place": "themes", "mood": "lord"}


def test_a_cutscene_without_a_track_gives_none():
    g, c = board(OPEN, figure("roman", "A1"))
    c = replace(c, act=replace(c.act, cutscenes=(scene({}),)))
    g.cutscene = "the-lord"
    assert music_mood.block(g, c, set())["music_scene"] is None


def test_the_snapshot_carries_the_word_and_the_scene():
    g, c = board(OPEN, figure("roman", "A1"), figure("henrik", "D1", side="foe"))
    shot = snapshot(g, c, {"open": True}, ())
    assert shot["music"] == "danger"
    assert shot["music_scene"] is None
