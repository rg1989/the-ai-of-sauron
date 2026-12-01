"""The music sheet, content/worlds/<world>/music.json (tools/music/sheet_file.py): a tone for every prompt and the
tracks, each music (filed at music/<place>/<mood>/) or an ambience loop (music/ambience/<mood or id>/), made from
words or taken from the old game's archive (`from`)."""

import json

import pytest
from music_fakes import TONE, write_json

from tools.music import sheet_file
from tools.music.sheet_file import MusicError


def test_the_sheet_reads_its_tracks_and_files_each_by_kind(mroots):
    sheet = sheet_file.load(mroots, "vale")
    assert sheet.tone == TONE
    assert sheet.tracks["village-dread"].folder == "village/dread"
    assert sheet.tracks["winter-wind"].folder == "ambience/winter-wind"
    assert sheet.tracks["village-grim"].source == "village/grim"
    assert sheet.tracks["village-dread"].source == ""


def test_a_made_track_is_named_by_its_id(mroots):
    track = sheet_file.load(mroots, "vale").tracks["inn-warm"]
    assert sheet_file.made_file(mroots, track) == mroots.music / "tavern" / "warm" / "inn-warm.mp3"


def test_the_words_sent_are_the_prompt_the_tone_and_the_old_prompts_tail():
    sheet = sheet_file.Sheet("vale", TONE, {})
    music = sheet_file.Track("inn", "music", "tavern", "warm", "A fiddle by a fire.", "")
    text = sheet_file.text_of(sheet, music)
    assert text.startswith("Instrumental background music for a tabletop fantasy RPG scene. A fiddle by a fire.")
    assert TONE in text and text.endswith("No vocals. Steady and loopable, sits under spoken narration.")
    loop = sheet_file.Track("wind", "ambience", "ambience", "wind", "Wind over snow.", "")
    text = sheet_file.text_of(sheet, loop)
    assert "no melody" in text and "no instruments" in text and "Wind over snow." in text and TONE in text


@pytest.mark.parametrize(
    ("track", "says"),
    [
        ({"kind": "song", "place": "v", "mood": "m", "prompt": "p"}, "kind"),
        ({"kind": "music", "mood": "m", "prompt": "p"}, "place"),
        ({"kind": "music", "place": "v", "prompt": "p"}, "mood"),
        ({"kind": "music", "place": "v", "mood": "m"}, "prompt"),
        ({"kind": "ambience", "place": "village", "prompt": "p"}, "ambience"),
        ({"kind": "music", "place": "v", "mood": "m", "from": "../x"}, "from"),
    ],
)
def test_a_wrong_track_is_named(mroots, track, says):
    write_json(mroots.content / "worlds" / "vale" / "music.json", {"tone": "t", "tracks": {"bad": track}})
    with pytest.raises(MusicError, match=says):
        sheet_file.load(mroots, "vale")


def test_a_world_without_a_sheet_says_where_it_goes(mroots):
    with pytest.raises(MusicError, match="content/worlds/elsewhere/music.json"):
        sheet_file.load(mroots, "elsewhere")


def test_the_two_sheets_of_the_repository_read():
    from tools.music.roots import Roots

    roots = Roots.default()
    for world in ("karnholt-vale", "dappled-downs"):
        sheet = sheet_file.load(roots, world)
        assert sheet.tone and sheet.tracks
        raw = json.loads((roots.content / "worlds" / world / "music.json").read_text())
        assert set(raw) == {"tone", "tracks"}
