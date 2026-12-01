"""A zone's music (game/content/check_music.py): `"music": {"place": "<place folder>", "explore": "<mood folder>"}`
names a folder of music/<place>/<mood>/ that holds a track, and a named place with music of its own stands in a roofed
building (the party is indoors there). A folder without a track is a problem: the zone would be silent."""

import json
from pathlib import Path
from types import SimpleNamespace

from game.config import REPO
from game.content import check_music
from game.content.library import load_all
from game.content.zones import build_zone

ROWS = ["........", ".####...", ".#__#...", ".#__+...", ".####...", "........"]
LEGEND = {".": "grass", "#": "wall", "_": "floor-wood", "+": "door"}


def zone(music=None, place_music=None, roofed=True, at="C3"):
    place = {"name": "The inn", "at": at, "about": "an inn"}
    if place_music is not None:
        place["music"] = place_music
    data = {
        "id": "hamlet",
        "name": "Hamlet",
        "width": 8,
        "height": 6,
        "rows": ROWS,
        "legend": LEGEND,
        "places": [place],
        "diorama": {"buildings": [{"id": "inn", "recipe": "inn", "box": [1, 1, 4, 4]}]},
    }
    if music is not None:
        data["music"] = music
    return build_zone(data, {}, {"inn": roofed})


def content_of(*zones):
    return SimpleNamespace(zones={z.id: z for z in zones})


def music_root(tmp_path, *folders):
    for folder in folders:
        (tmp_path / "music" / folder).mkdir(parents=True)
        (tmp_path / "music" / folder / "a.mp3").write_text("x")
    return tmp_path


def test_a_zone_names_its_place_and_mood_and_keeps_them():
    assert zone({"place": "village", "explore": "grim"}).music == {"place": "village", "explore": "grim"}
    assert zone().music == {}


def test_a_zone_whose_folders_hold_tracks_is_sound(tmp_path):
    art = music_root(tmp_path, "village/grim", "tavern/grim")
    music = {"place": "village", "explore": "grim"}
    found = check_music.problems(content_of(zone(music, {"place": "tavern", "explore": "grim"})), art)
    assert found == []


def test_a_zone_without_music_is_silent_and_sound(tmp_path):
    (tmp_path / "music").mkdir()
    assert check_music.problems(content_of(zone()), tmp_path) == []


def test_a_tree_without_a_music_library_plays_silent_and_is_not_stopped(tmp_path):
    """music/ is git-ignored like art/; a fresh clone or a test's game root may have none: the page is silent."""
    assert check_music.problems(content_of(zone({"place": "village", "explore": "grim"})), tmp_path) == []


def test_a_missing_folder_is_named_the_zone_would_be_silent(tmp_path):
    art = music_root(tmp_path, "village/grim")
    found = check_music.problems(content_of(zone({"place": "village", "explore": "calm"})), art)
    assert found == ["zone hamlet: music/village/calm/ holds no track (.mp3) and the music sheet plans none"]
    found = check_music.problems(content_of(zone({"place": "village", "explore": "grim"}, {"place": "tavern"})), art)
    assert found == ["zone hamlet: place The inn: its music names no explore mood (a mood folder of music/tavern/)"]


def test_a_wrong_music_block_is_named(tmp_path):
    (tmp_path / "music").mkdir()
    found = check_music.problems(content_of(zone({"place": "village", "explore": "grim", "wind": "x"})), tmp_path)
    assert any("unknown key 'wind'" in problem for problem in found)
    found = check_music.problems(content_of(zone("village")), tmp_path)
    assert found == ['zone hamlet: music is not {"place": ..., "explore": ...}']


def test_a_place_with_its_own_music_stands_indoors(tmp_path):
    art = music_root(tmp_path, "village/grim", "tavern/grim")
    music, inn = {"place": "village", "explore": "grim"}, {"place": "tavern", "explore": "grim"}
    found = check_music.problems(content_of(zone(music, inn, roofed=False)), art)
    assert found == ["zone hamlet: place The inn has music of its own but stands in no roofed building"]
    found = check_music.problems(content_of(zone(music, inn, at="G6")), art)
    assert found == ["zone hamlet: place The inn has music of its own but stands in no roofed building"]


def test_every_campaign_of_the_repository_has_its_tracks():
    contents, _ = load_all(Path(REPO) / "content")
    for content in contents.values():
        assert check_music.problems(content, Path(REPO)) == []


def sheet(tmp_path, world, tracks):
    folder = tmp_path / "content" / "worlds" / world
    folder.mkdir(parents=True)
    (folder / "music.json").write_text(json.dumps({"tone": "grim", "tracks": tracks}))
    return tmp_path / "content"


def world_content(root, *zones, act=None):
    return SimpleNamespace(zones={z.id: z for z in zones}, root=str(root), world={"id": "vale"}, act=act)


def test_the_states_of_play_are_moods_of_the_same_block(tmp_path):
    art = music_root(tmp_path, "village/grim", "village/dread", "village/combat", "village/boss")
    music = {"place": "village", "explore": "grim", "danger": "dread", "fight": "combat", "boss": "boss"}
    assert check_music.problems(content_of(zone(music)), art) == []


def test_a_folder_the_music_sheet_plans_is_no_problem_until_it_is_made(tmp_path):
    art = music_root(tmp_path, "village/grim")
    music = {"place": "village", "explore": "grim", "danger": "dread", "fight": "combat"}
    root = sheet(tmp_path, "vale", {"village-dread": {"kind": "music", "place": "village", "mood": "dread"}})
    found = check_music.problems(world_content(root, zone(music)), art)
    assert found == ["zone hamlet: music/village/combat/ holds no track (.mp3) and the music sheet plans none"]


def test_an_ambience_without_a_loop_is_silent_and_sound(tmp_path):
    art = music_root(tmp_path, "village/grim")
    data = zone({"place": "village", "explore": "grim"})
    from dataclasses import replace

    assert check_music.problems(content_of(replace(data, ambience="meadow")), art) == []
    assert check_music.problems(content_of(replace(data, ambience=["wind"])), art) == [
        "zone hamlet: its ambience is not the name of a loop (a folder of music/ambience/)"
    ]


def test_a_place_with_an_ambience_of_its_own_stands_indoors(tmp_path):
    art = music_root(tmp_path, "village/grim")
    built = zone({"place": "village", "explore": "grim"}, at="G6")
    from dataclasses import replace

    places = ({**built.places[0], "ambience": "hearth"},)
    found = check_music.problems(content_of(replace(built, places=places)), art)
    assert found == ["zone hamlet: place The inn has music of its own but stands in no roofed building"]
    places = ({**built.places[0], "ambience": ""},)
    found = check_music.problems(content_of(replace(built, places=places)), art)
    assert "zone hamlet: place The inn: its ambience is not the name of a loop (a folder of music/ambience/)" in found


def test_a_cutscene_names_a_track_that_is_there_or_planned(tmp_path):
    art = music_root(tmp_path, "village/grim", "themes/lord")
    root = sheet(tmp_path, "vale", {"romance": {"kind": "music", "place": "themes", "mood": "romance"}})

    def scene(music):
        return SimpleNamespace(id="meeting", music=music)

    act = SimpleNamespace(
        cutscenes=(scene({"place": "themes", "mood": "lord"}), scene({"place": "themes", "mood": "romance"}))
    )
    assert check_music.problems(world_content(root, act=act), art) == []
    act = SimpleNamespace(cutscenes=(scene({"place": "themes", "mood": "waltz"}), scene({"place": "themes"})))
    assert check_music.problems(world_content(root, act=act), art) == [
        "cutscene meeting: music/themes/waltz/ holds no track (.mp3) and the music sheet plans none",
        'cutscene meeting: music is not {"place": ..., "mood": ...}',
    ]


def test_a_sheet_track_is_filed_by_its_kind():
    assert check_music.folder_of("inn", {"kind": "music", "place": "tavern", "mood": "calm"}) == "tavern/calm"
    assert check_music.folder_of("winter-wind", {"kind": "ambience"}) == "ambience/winter-wind"
    assert check_music.folder_of("hearth-2", {"kind": "ambience", "mood": "hearth"}) == "ambience/hearth"
