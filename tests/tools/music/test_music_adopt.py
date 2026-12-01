"""`python -m tools.music adopt <world> [<id>...]` (tools/music/adopt.py): a track the sheet takes `from` the old
game's archive is copied unchanged, under its own name, into the folder the sheet files it in, and the credits file
gets its line once. Free: it sends nothing."""

from music_fakes import SHEET, deps_of, write_json

from tools.music.cli import main


def adopt(roots, web, *ids, said=None):
    return main(["adopt", "vale", *ids], deps_of(roots, web, [] if said is None else said))


def test_every_track_taken_from_the_archive_is_copied_into_its_folder(mroots, lyria):
    said = []
    assert adopt(mroots, lyria, said=said) == 0
    assert (mroots.music / "village" / "grim" / "village-grim-1.mp3").read_bytes() == b"ID3 old"
    assert (mroots.music / "village" / "combat" / "combat-dread.mp3").exists()
    assert not (mroots.music / "village" / "combat" / "combat-reel.mp3").exists()
    assert lyria.calls == []
    assert any("village-grim: copied" in line for line in said)


def test_the_credits_get_one_line_a_file(mroots, lyria):
    adopt(mroots, lyria)
    adopt(mroots, lyria)
    text = mroots.credits.read_text()
    assert text.startswith("# Credits\n\n## Something else\n\nWords.\n")
    assert text.count("## The old project's music (tools.music adopt)") == 1
    line = (
        "- `music/village/grim/village-grim-1.mp3` (vale, track village-grim): the old project's "
        "`music/village/grim/village-grim-1.mp3`, copied unchanged on 2026-11-19."
    )
    assert text.count(line) == 1


def test_a_track_adopted_before_is_left_alone(mroots, lyria):
    adopt(mroots, lyria, "village-grim")
    kept = mroots.music / "village" / "grim" / "village-grim-1.mp3"
    kept.write_bytes(b"ID3 kept")
    said = []
    assert adopt(mroots, lyria, "village-grim", said=said) == 0
    assert kept.read_bytes() == b"ID3 kept"
    assert any("adopted before" in line for line in said)


def test_a_folder_of_several_tracks_needs_the_file_named(mroots, lyria):
    tracks = {"fight": {"kind": "music", "place": "village", "mood": "combat", "from": "battlefield/combat"}}
    write_json(mroots.content / "worlds" / "vale" / "music.json", {**SHEET, "tracks": tracks})
    said = []
    assert adopt(mroots, lyria, said=said) == 1
    assert any("holds 2 tracks: name one" in line for line in said)


def test_a_source_the_archive_lacks_is_named(mroots, lyria):
    tracks = {"fight": {"kind": "music", "place": "village", "mood": "combat", "from": "harbor/calm"}}
    write_json(mroots.content / "worlds" / "vale" / "music.json", {**SHEET, "tracks": tracks})
    said = []
    assert adopt(mroots, lyria, said=said) == 1
    assert any("the archive has no track at harbor/calm" in line for line in said)


def test_a_track_made_from_words_is_not_adopted(mroots, lyria):
    said = []
    assert adopt(mroots, lyria, "village-dread", said=said) == 2
    assert any("takes nothing from the archive" in line for line in said)
