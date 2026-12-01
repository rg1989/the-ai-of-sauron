"""`python -m tools.pictures paint`: one Gemini picture a card, into the place its kind belongs, with the figure
tool's money rules in code. Gemini is the fake HTTP layer of picture_fakes.py."""

import hashlib
import json

from picture_fakes import (
    GROUND_STYLE,
    INDEX,
    STYLE,
    card_file,
    deps_of,
    ground_file,
    jpeg,
    no_picture_answer,
    painted,
    picture_answer,
)

from tools.figures import gemini
from tools.pictures.cli import main

YES = "Yes, paint the cards"


def paint(roots, web, *ids, yes=YES, cap="$0.30", extra=(), said=None, env=None):
    argv = ["paint", "vale", *ids, *extra]
    if yes is not None:
        argv += ["--yes", yes]
    if cap is not None:
        argv += ["--cap", cap]
    return main(argv, deps_of(roots, web, [] if said is None else said, env))


def rows(roots):
    return [line for line in roots.spend.read_text().splitlines() if line.startswith("| 2026")]


def test_a_cutscene_card_is_painted_at_its_aspect_into_its_acts_cutscene_folder(proots, gweb):
    assert paint(proots, gweb, "rockfall") == 0
    assert card_file(proots, "rockfall").read_bytes() == jpeg()
    _, url, headers, _ = gweb.calls[0]
    assert "gemini-nano-banana-2.1:generateContent" in url and headers["x-goog-api-key"] == "g"
    body = gweb.bodies()[0]
    assert body["contents"][0]["parts"][0]["text"] == STYLE + " Rocks fall on a road."
    assert body["generationConfig"]["imageConfig"] == {"aspectRatio": "16:9", "imageSize": "2K"}


def test_a_cover_and_an_interlude_go_to_the_same_folder(proots, gweb):
    assert paint(proots, gweb, "cover", "inn-room", cap="$0.12") == 0
    assert card_file(proots, "cover").exists() and card_file(proots, "inn-room").exists()


def test_its_spend_line_is_written_before_the_call_and_filled_after(proots, gweb):
    seen = []
    real_send = gweb.send

    def send(*args):
        seen.append(rows(proots)[-1])
        return real_send(*args)

    gweb.send = send
    paint(proots, gweb, "rockfall", extra=("--job", "gothic cast"))
    assert seen[0].endswith("| $0.06 | |")
    assert "| gothic cast ($0.30) | Gemini gemini-nano-banana-2.1 image, 2K, 16:9 |" in seen[0]
    assert "scene card `rockfall` (cutscene, vale), try 1" in seen[0]
    assert rows(proots)[-1].endswith("| about $0.06 (the API gives no price: 1680 image tokens, 900 thought tokens) |")
    assert "### tools.pictures: gothic cast" in proots.spend.read_text()


def test_a_painted_card_is_never_painted_again(proots, gweb):
    painted(card_file(proots, "rockfall"), b"the lead's picture")
    said = []
    assert paint(proots, gweb, "rockfall", said=said) == 0
    assert gweb.calls == []
    assert card_file(proots, "rockfall").read_bytes() == b"the lead's picture"
    assert any("painted before" in line for line in said)


def test_paint_without_ids_paints_only_the_cards_not_painted(proots, gweb):
    painted(card_file(proots, "cover"))
    painted(ground_file(proots))
    assert paint(proots, gweb, cap="$0.12") == 0
    assert len(gweb.calls) == 2
    assert card_file(proots, "rockfall").exists() and card_file(proots, "inn-room").exists()


def test_no_yes_no_cap_a_credit_cap_or_no_key_is_refused_before_any_call(proots, gweb):
    assert paint(proots, gweb, "rockfall", yes=None) == 2
    assert paint(proots, gweb, "rockfall", cap=None) == 2
    assert paint(proots, gweb, "rockfall", cap="30") == 2
    assert paint(proots, gweb, "rockfall", env={}) == 2
    assert gweb.calls == []
    assert rows(proots) == []


def test_the_cap_stops_the_picture_that_would_pass_it(proots, gweb):
    said = []
    assert paint(proots, gweb, "cover", "rockfall", cap="$0.10", said=said) == 2
    assert len(gweb.calls) == 1
    assert card_file(proots, "cover").exists() and not card_file(proots, "rockfall").exists()
    assert any("cap" in line for line in said)


def test_one_try_a_card_a_failed_one_needs_again_and_new_words(proots, gweb):
    gweb.answers = [no_picture_answer()]
    assert paint(proots, gweb, "rockfall") == 1
    assert not card_file(proots, "rockfall").exists()
    assert "FAILED" in rows(proots)[-1]
    assert paint(proots, gweb, "rockfall") == 2  # no --again
    assert paint(proots, gweb, "rockfall", extra=("--again",)) == 2  # the same words
    assert len(gweb.calls) == 1
    assert paint(proots, gweb, "rockfall", yes="Yes, once more", extra=("--again",)) == 0
    assert card_file(proots, "rockfall").exists()
    assert "try 2" in rows(proots)[-1]


def test_again_on_a_painted_card_sets_the_old_picture_aside(proots, gweb):
    painted(card_file(proots, "rockfall"), b"old")
    assert paint(proots, gweb, "rockfall", extra=("--again",)) == 0
    assert (card_file(proots, "rockfall").parent / "rockfall.old1.jpg").read_bytes() == b"old"
    assert card_file(proots, "rockfall").read_bytes() == jpeg()
    assert paint(proots, gweb, "rockfall", extra=("--again",)) == 2  # the kept try's words: refused
    assert len(gweb.calls) == 1


def test_a_ground_is_painted_to_the_kit_with_its_index_entry(proots, gweb):
    gweb.answers = [picture_answer(jpeg(2400, 1792))]
    assert paint(proots, gweb, "ground-hamlet") == 0
    path = ground_file(proots)
    data = path.read_bytes()
    assert gweb.bodies()[0]["contents"][0]["parts"][0]["text"] == GROUND_STYLE + " Frozen earth."
    assert gweb.bodies()[0]["generationConfig"]["imageConfig"]["aspectRatio"] == "4:3"
    text = (proots.content / "kit" / "index.json").read_text()
    index = json.loads(text)
    assert index["grounds"]["hamlet"] == {
        "file": "grounds/hamlet.jpg",
        "px": [2400, 1792],
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data),
        "usd": 0.06,
        "made": "2026-11-19",
    }
    assert index["pieces"] == INDEX["pieces"] and index["grounds"]["old"] == INDEX["grounds"]["old"]
    assert text == json.dumps(index, indent=1) + "\n"  # the file keeps its own form


def test_a_ground_painted_again_gets_a_new_file_name(proots, gweb):
    """A remote screen keeps an old painting under its old name (LESSONS R13, R48)."""
    assert paint(proots, gweb, "ground-hamlet") == 0
    assert paint(proots, gweb, "ground-hamlet", yes="Yes, paint it again", extra=("--again",)) == 0
    assert ground_file(proots).exists() and ground_file(proots, "hamlet-r2.jpg").exists()
    index = json.loads((proots.content / "kit" / "index.json").read_text())
    assert index["grounds"]["hamlet"]["file"] == "grounds/hamlet-r2.jpg"


def test_a_painted_ground_the_index_lacks_gets_its_entry_for_free(proots, gweb):
    painted(ground_file(proots), jpeg(800, 600))
    assert paint(proots, gweb, "ground-hamlet") == 0
    assert gweb.calls == []
    index = json.loads((proots.content / "kit" / "index.json").read_text())
    assert index["grounds"]["hamlet"]["px"] == [800, 600]
    assert index["grounds"]["hamlet"]["usd"] == 0.06


def test_the_picture_tool_calls_the_figure_tools_one_gemini_call(proots, gweb, monkeypatch):
    asked = []

    def fake_paint(web, key, text, aspect="3:4"):
        asked.append((text, aspect))
        return jpeg(), {}

    monkeypatch.setattr(gemini, "paint", fake_paint)
    assert paint(proots, gweb, "rockfall") == 0
    assert asked == [(STYLE + " Rocks fall on a road.", "16:9")]
    assert gweb.calls == []
