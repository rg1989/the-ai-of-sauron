"""`plan` (which cards are painted and what the rest costs; free) and `sheet` (one page of the painted cards)."""

import json

from picture_fakes import card_file, deps_of, ground_file, painted

from tools.pictures.cli import main


def run(roots, *argv, web=None):
    said = []
    return main(list(argv), deps_of(roots, web, said, env={})), "\n".join(said)


def line_of(text, card):
    return next(line for line in text.splitlines() if line.strip().startswith(card + " "))


def test_plan_shows_each_card_painted_or_not_and_what_the_rest_costs(proots, gweb):
    painted(card_file(proots, "cover"))
    painted(ground_file(proots))
    code, text = run(proots, "plan", "vale", web=gweb)
    assert code == 0
    assert gweb.calls == []  # free
    assert "painted" in line_of(text, "cover") and "art/cutscenes/the-call/cover.jpg" in line_of(text, "cover")
    assert "not painted" in line_of(text, "rockfall") and "$0.06" in line_of(text, "rockfall")
    assert "16:9" in line_of(text, "rockfall") and "cutscene" in line_of(text, "rockfall")
    ground = line_of(text, "ground-hamlet")
    assert "painted" in ground and "art/kit/grounds/hamlet.jpg" in ground and "not in the kit index" in ground
    assert "Left to pay: 2 pictures (about $0.12)" in text


def test_plan_reads_a_ground_from_the_kit_index(proots):
    index_file = proots.content / "kit" / "index.json"
    index = json.loads(index_file.read_text())
    index["grounds"]["hamlet"] = {"file": "grounds/hamlet-r3.jpg"}
    index_file.write_text(json.dumps(index, indent=1) + "\n")
    painted(ground_file(proots, "hamlet-r3.jpg"))
    _, text = run(proots, "plan", "vale", "ground-hamlet")
    ground = line_of(text, "ground-hamlet")
    assert "painted" in ground and "hamlet-r3.jpg" in ground and "not in the kit index" not in ground
    assert "Left to pay: 0 pictures" in text


def test_plan_names_a_failed_try(proots, gweb):
    state = proots.art / "kit" / "raw" / "vale" / "pictures.state.json"
    state.parent.mkdir(parents=True)
    state.write_text(json.dumps({"rockfall": {"tries": 1, "failed": "no picture", "yes": "Yes"}}))
    _, text = run(proots, "plan", "vale")
    assert "failed (no picture)" in line_of(text, "rockfall") and "--again" in line_of(text, "rockfall")


def test_the_sheet_page_shows_the_painted_cards_with_their_texts(proots):
    painted(card_file(proots, "cover"))
    painted(ground_file(proots))
    code, text = run(proots, "sheet", "vale")
    assert code == 0
    page = (proots.recordings / "pictures" / "vale" / "sheet.html").read_text()
    assert "../../../art/cutscenes/the-call/cover.jpg" in page
    assert "../../../art/kit/grounds/hamlet.jpg" in page
    assert "A lord at a door." in page and "cover" in page
    assert "rockfall" in page and "not painted" in page  # an unpainted card is named, with no picture
    assert "sheet.html" in text
