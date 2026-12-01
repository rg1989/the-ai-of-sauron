"""`python -m tools.music plan <world>` (tools/music/plan.py, wants.py): for every zone, indoor place and state of
play, the folder the game asks for and what plays, with what a state falls back to; then the sheet's tracks
(adopted, made, or to make with the price) and what is left to pay. Free: it sends nothing."""

from music_fakes import SHEET, deps_of, put_track, write_json

from tools.music.cli import main


def plan(roots, web, world="vale"):
    said = []
    assert main(["plan", world], deps_of(roots, web, said)) == 0
    assert web.calls == []
    return "\n".join(said)


def test_each_state_of_the_zone_names_its_folder_and_what_plays_today(mroots, lyria):
    put_track(mroots.music, "village/grim/village-grim-1.mp3")
    text = plan(mroots, lyria)
    assert "zone hamlet" in text
    assert "explore  village/grim: plays (1 track)" in text
    assert "danger   village/dread: to make (village-dread); until then village/grim" in text
    assert "fight    village/combat: to adopt (village-combat); until then village/grim" in text
    assert "boss     names none: falls back to fight; plays village/grim" in text


def test_a_place_indoors_asks_its_own_and_its_zones_for_the_rest(mroots, lyria):
    put_track(mroots.music, "village/grim/village-grim-1.mp3")
    put_track(mroots.music, "village/combat/combat-dread.mp3")
    text = plan(mroots, lyria)
    assert "place The inn (indoors)" in text
    assert "explore  tavern/warm: to make (inn-warm); until then village/grim" in text
    assert "fight    names none (the zone's village/combat); plays village/combat" in text


def test_the_ambience_of_the_zone_and_of_the_place(mroots, lyria):
    text = plan(mroots, lyria)
    assert "ambience winter-wind: to make (winter-wind); until then silent" in text
    assert "ambience hearth: no loop and none planned: silent (the zone's loop is muffled indoors)" in text


def test_a_cutscene_that_names_a_track_is_listed(mroots, lyria):
    text = plan(mroots, lyria)
    assert "cutscene the-lord (act the-call): themes/lord: no track and none planned: silent" in text


def test_the_tracks_of_the_sheet_and_what_is_left_to_pay(mroots, lyria):
    put_track(mroots.music, "village/grim/village-grim-1.mp3")
    put_track(mroots.music, "tavern/warm/inn-warm.mp3")
    text = plan(mroots, lyria)
    assert "village-grim       music    village/grim: adopted (music/village/grim/village-grim-1.mp3)" in text
    assert (
        "village-combat     music    village/combat: to adopt from the archive's battlefield/combat/combat-dread (free)"
        in text
    )
    assert "village-dread      music    village/dread: to make, $0.08" in text
    assert "inn-warm           music    tavern/warm: made (music/tavern/warm/inn-warm.mp3)" in text
    assert "winter-wind        ambience ambience/winter-wind: to make, $0.08" in text
    assert "Left to pay: 2 tracks (about $0.16) (one try each). Left to adopt: 1 (free)." in text


def test_a_track_no_zone_or_cutscene_asks_for_says_so(mroots, lyria):
    sheet = {
        **SHEET,
        "tracks": {
            **SHEET["tracks"],
            "crypt-boss": {"kind": "music", "place": "crypt", "mood": "bride", "prompt": "p"},
        },
    }
    write_json(mroots.content / "worlds" / "vale" / "music.json", sheet)
    text = plan(mroots, lyria)
    assert "crypt-boss         music    crypt/bride: to make, $0.08 (nothing asks for it yet)" in text
    assert "village-dread      music    village/dread: to make, $0.08\n" in text + "\n"
