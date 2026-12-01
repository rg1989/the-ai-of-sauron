"""`python -m tools.music sheet <world>` (tools/music/page.py): one page of every track of the sheet with a player
control each for the owner's ear, in recordings/music/<world>/sheet.html. The page plays nothing by itself, and it
says that nobody on the project could hear the choices. Free."""

from music_fakes import deps_of, put_track

from tools.music.cli import main


def page(roots, web):
    said = []
    assert main(["sheet", "vale"], deps_of(roots, web, said)) == 0
    out = roots.recordings / "music" / "vale" / "sheet.html"
    assert str(out) in said[-1]
    return out.read_text()


def test_every_track_has_a_control_that_plays_only_when_pressed(mroots, lyria):
    put_track(mroots.music, "village/grim/village-grim-1.mp3")
    text = page(mroots, lyria)
    assert text.count("<audio") == 1
    assert '<audio controls preload="none" src="../../../music/village/grim/village-grim-1.mp3">' in text
    assert "autoplay" not in text and "<script" not in text
    for tid in ("village-grim", "village-combat", "village-dread", "inn-warm", "winter-wind"):
        assert tid in text


def test_each_track_shows_the_words_it_was_or_will_be_made_from(mroots, lyria):
    put_track(mroots.music, "village/grim/village-grim-1.mp3")
    text = page(mroots, lyria)
    assert "Place: village. Grim." in text  # the archive's own prompt for an adopted track
    assert "A village holds its breath." in text


def test_it_says_that_the_owners_ear_decides(mroots, lyria):
    text = page(mroots, lyria)
    assert "Nobody on this project can hear" in text
    assert "the owner's ear decides" in text
