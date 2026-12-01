"""`python -m tools.music make <world> [<id>...] --yes "<words>" --cap $<dollars>` (tools/music/make.py, lyria.py):
one Lyria call a track through the Gemini key, the old game's call (dm/media/music.py: lyria-3.5 generateContent,
the prompt as the only part, the audio as inline data), with the figure tool's money rules in code. Lyria is the
fake HTTP layer of music_fakes.py."""

import json

from music_fakes import TONE, deps_of, no_track_answer, put_track, track_answer

from tools.music.cli import main

YES = "Yes, make the gothic music"


def make(roots, web, *ids, yes=YES, cap="$0.16", extra=(), said=None, env=None):
    argv = ["make", "vale", *ids, *extra]
    if yes is not None:
        argv += ["--yes", yes]
    if cap is not None:
        argv += ["--cap", cap]
    return main(argv, deps_of(roots, web, [] if said is None else said, env))


def rows(roots):
    return [line for line in roots.spend.read_text().splitlines() if line.startswith("| 2026")]


def tries(roots):
    return json.loads((roots.music / "vale.tries.json").read_text())


def test_a_whole_make_sends_the_old_call_once_a_track_and_files_each(mroots, lyria):
    assert make(mroots, lyria, "village-dread", "winter-wind") == 0
    assert len(lyria.calls) == 2
    method, url, headers, _ = lyria.calls[0]
    assert method == "POST"
    assert url == "https://generativelanguage.googleapis.com/v1beta/models/lyria-3.5:generateContent"
    assert headers == {"Content-Type": "application/json", "x-goog-api-key": "g"}
    body = json.loads(lyria.calls[0][3])
    assert list(body) == ["contents"] and len(body["contents"][0]["parts"]) == 1
    texts = lyria.texts()
    assert "A village holds its breath." in texts[0] and TONE in texts[0] and "No vocals" in texts[0]
    assert "no melody" in texts[1]
    assert (mroots.music / "village" / "dread" / "village-dread.mp3").read_bytes() == b"ID3 made"
    assert (mroots.music / "ambience" / "winter-wind" / "winter-wind.mp3").read_bytes() == b"ID3 made"


def test_without_ids_it_makes_every_track_not_made_and_never_one_taken_from_the_archive(mroots, lyria):
    put_track(mroots.music, "tavern/warm/inn-warm.mp3")
    assert make(mroots, lyria) == 0
    assert len(lyria.calls) == 2  # village-dread and winter-wind; inn-warm is made, the others are adopted


def test_without_the_owners_words_or_a_cap_nothing_is_sent(mroots, lyria):
    said = []
    assert make(mroots, lyria, yes=None, said=said) == 2
    assert "--yes" in said[-1] and "Nothing was sent" in said[-1]
    assert make(mroots, lyria, cap=None, said=said) == 2
    assert "--cap" in said[-1]
    assert make(mroots, lyria, cap="40", said=said) == 2
    assert "in dollars" in said[-1]
    assert lyria.calls == [] and rows(mroots) == []


def test_without_the_gemini_key_nothing_is_sent(mroots, lyria):
    said = []
    assert make(mroots, lyria, env={}, said=said) == 2
    assert "GEMINI_API_KEY" in said[-1] and lyria.calls == []


def test_the_spend_line_is_written_before_the_call_and_its_real_after(mroots, lyria):
    seen = []
    real_send = lyria.send

    def send(*args):
        seen.append(rows(mroots)[-1])
        return real_send(*args)

    lyria.send = send
    assert make(mroots, lyria, "village-dread") == 0
    before = seen[0]
    assert before.endswith("| $0.08 | |")
    assert "Gemini lyria-3.5 music" in before and "village-dread" in before and "try 1" in before
    after = rows(mroots)[-1]
    assert "about $0.08" in after and after.startswith(before[: -len(" |")])
    assert "### tools.music: vale music ($0.16)" in mroots.spend.read_text()


def test_the_cap_stops_a_call_that_would_pass_it(mroots, lyria):
    said = []
    assert make(mroots, lyria, "village-dread", "winter-wind", cap="$0.10", said=said) == 2  # the whole run stops
    assert len(lyria.calls) == 1
    assert any("would pass the cap" in line for line in said)
    assert not (mroots.music / "ambience" / "winter-wind" / "winter-wind.mp3").exists()


def test_a_made_track_is_never_sent_again_without_again(mroots, lyria):
    make(mroots, lyria, "village-dread")
    said = []
    assert make(mroots, lyria, "village-dread", said=said) == 0
    assert len(lyria.calls) == 1 and any("made before" in line for line in said)


def test_one_try_a_track_and_a_second_needs_again_with_new_words(mroots, lyria):
    lyria.answers = [no_track_answer()]
    said = []
    assert make(mroots, lyria, "village-dread", said=said) == 1
    assert tries(mroots)["village-dread"]["failed"]
    assert "FAILED" in rows(mroots)[-1]
    assert make(mroots, lyria, "village-dread", said=said) == 2
    assert "--again" in said[-1]
    assert make(mroots, lyria, "village-dread", extra=["--again"], said=said) == 2
    assert "new words" in said[-1]
    assert len(lyria.calls) == 1
    lyria.answers = [track_answer(b"ID3 second")]
    assert make(mroots, lyria, "village-dread", yes="Try the dread once more", extra=["--again"]) == 0
    assert (mroots.music / "village" / "dread" / "village-dread.mp3").read_bytes() == b"ID3 second"
    assert tries(mroots)["village-dread"]["tries"] == 2


def test_again_on_a_made_track_sets_the_old_one_aside_out_of_the_library(mroots, lyria):
    make(mroots, lyria, "village-dread")
    lyria.answers = [track_answer(b"ID3 new")]
    assert make(mroots, lyria, "village-dread", yes="Make it again, slower", extra=["--again"]) == 0
    folder = mroots.music / "village" / "dread"
    assert (folder / "village-dread.mp3").read_bytes() == b"ID3 new"
    assert (folder / "village-dread.mp3.old1").read_bytes() == b"ID3 made"
    assert sorted(p.name for p in folder.glob("*.mp3")) == ["village-dread.mp3"]


def test_a_track_taken_from_the_archive_is_refused(mroots, lyria):
    said = []
    assert make(mroots, lyria, "village-grim", said=said) == 2
    assert "adopt" in said[-1] and lyria.calls == []
