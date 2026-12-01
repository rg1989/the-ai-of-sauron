"""`python -m tools.figures paint`: one Gemini picture a figure, the text style + look + pose, with the money rules
in code. Gemini is the fake HTTP layer of fakes.py."""

import json

from fakes import JPEG, POSE, STYLE, painted, picture_answer

from tools.figures.cli import main
from tools.figures.deps import Deps

YES = "Yes, paint them"


def paint(roots, web, *ids, yes=YES, cap="$0.20", extra=(), said=None):
    argv = ["paint", "vale", *ids, *extra]
    if yes is not None:
        argv += ["--yes", yes]
    if cap is not None:
        argv += ["--cap", cap]
    lines = [] if said is None else said
    deps = Deps(
        roots=roots,
        web=web,
        env={"GEMINI_API_KEY": "g"},
        say=lines.append,
        sleep=lambda _s: None,
        now=lambda: "2026-11-19 12:00",
    )
    return main(argv, deps)


def rows(roots):
    return [line for line in roots.spend.read_text().splitlines() if line.startswith("| 2026")]


def test_a_painting_is_the_style_the_look_and_the_pose(roots, web):
    assert paint(roots, web, "lord") == 0
    assert roots.painting("vale", "lord").read_bytes() == JPEG
    method, url, headers, data = web.calls[0]
    assert "gemini-nano-banana-2.1:generateContent" in url and headers["x-goog-api-key"] == "g"
    body = json.loads(data)
    assert body["contents"][0]["parts"][0]["text"] == STYLE + "A pale lord. " + POSE
    assert body["generationConfig"]["imageConfig"] == {"aspectRatio": "3:4", "imageSize": "2K"}


def test_its_spend_line_is_written_before_the_call_and_filled_after(roots, web):
    seen = []
    real_send = web.send

    def send(*args):
        seen.append(rows(roots)[-1])
        return real_send(*args)

    web.send = send
    paint(roots, web, "lord", extra=("--job", "gothic cast"))
    assert seen[0].endswith("| $0.06 | |")
    assert "gothic cast ($0.20)" in seen[0] and "the lord (vale/lord), painting, try 1" in seen[0]
    assert rows(roots)[-1].endswith("| about $0.06 (the API gives no price: 1680 image tokens, 900 thought tokens) |")


def test_a_painted_figure_is_not_painted_again(roots, web):
    painted(roots, "vale", "lord")
    assert paint(roots, web, "lord") == 0
    assert web.calls == []


def test_the_cap_stops_the_picture_that_would_pass_it(roots, web):
    said = []
    assert paint(roots, web, "lord", "ilona", cap="$0.10", said=said) != 0
    assert len(web.calls) == 1
    assert roots.painting("vale", "lord").exists() and not roots.painting("vale", "ilona").exists()
    assert any("cap" in line for line in said)


def test_no_yes_no_cap_or_a_credit_cap_is_refused_before_any_call(roots, web):
    assert paint(roots, web, "lord", yes=None) != 0
    assert paint(roots, web, "lord", cap=None) != 0
    assert paint(roots, web, "lord", cap="40") != 0  # credits are Tripo's; a picture's cap is in dollars
    assert web.calls == []


def test_a_failed_picture_is_counted_and_needs_again_with_new_words(roots, web):
    web.gemini = [{"candidates": [{"content": {"parts": [{"text": "no"}]}}]}, picture_answer()]
    said = []
    assert paint(roots, web, "lord", said=said) != 0
    assert "FAILED" in rows(roots)[-1]
    assert paint(roots, web, "lord", said=said) != 0
    assert paint(roots, web, "lord", extra=("--again",), said=said) != 0
    assert len(web.calls) == 1
    assert paint(roots, web, "lord", yes="Yes, paint the lord again", extra=("--again",)) == 0
    assert roots.painting("vale", "lord").read_bytes() == JPEG
    assert "try 2" in rows(roots)[-1]


def test_painting_again_sets_the_old_figure_aside(roots, web):
    painted(roots, "vale", "lord").write_bytes(b"old picture")
    roots.state("vale", "lord").write_text(json.dumps({"start_balance": 1.0}))
    roots.part("vale", "lord", "model").write_bytes(b"old model")
    assert paint(roots, web, "lord", yes="Yes, paint the lord again", extra=("--again",)) == 0
    raw = roots.raw("vale")
    assert (raw / "lord.old1.jpg").read_bytes() == b"old picture"
    assert (raw / "lord.old1.model.glb").read_bytes() == b"old model"
    assert (raw / "lord.old1.state.json").exists()
    assert roots.painting("vale", "lord").read_bytes() == JPEG
    assert not roots.part("vale", "lord", "model").exists()
    assert "try 2" in rows(roots)[-1]
