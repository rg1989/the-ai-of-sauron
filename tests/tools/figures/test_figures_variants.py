"""Variants on the casting sheet: the same model as a figure of the sheet with its own size, height and tint. `adopt`
writes the variant's catalogue entry (free, no file work); `plan` lists it with nothing to pay; the paid commands
refuse it."""

import json

import pytest
from fakes import SHEET, glb_bytes, rigged_doc

from tools.figures import casting
from tools.figures.cli import main
from tools.figures.deps import Deps

PLACEHOLDER = "LOOK AT THE MODEL AND WRITE THIS"
VARIANTS = {
    "pale-lord": {"of": "lord", "name": "the pale lord", "tall": 0.92, "tint": "#c4ccd8"},
    "big-wolf": {"of": "wolf", "name": "the pack leader", "size": "large", "tint": "#5a5048"},
}


def with_variants(roots, variants=VARIANTS):
    sheet = json.loads(json.dumps(SHEET))
    sheet["variants"] = variants
    roots.casting("vale").write_text(json.dumps(sheet))


def run(roots, *argv, web=None):
    said = []
    deps = Deps(roots=roots, web=web, env={}, say=said.append, sleep=lambda _s: None, now=lambda: "x")
    return main(list(argv), deps), "\n".join(said)


def catalog(roots):
    return json.loads(roots.catalog().read_text())


def adopted_lord(roots):
    path = roots.shrunk("vale", "lord")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(glb_bytes(rigged_doc()))
    assert run(roots, "adopt", "vale", "lord")[0] == 0


def test_the_sheet_reads_its_variants(roots):
    with_variants(roots)
    sheet = casting.load(roots, "vale")
    pale = sheet.variants["pale-lord"]
    assert (pale.of, pale.name, pale.tall, pale.tint, pale.size) == ("lord", "the pale lord", 0.92, "#c4ccd8", None)
    assert sheet.variants["big-wolf"].size == "large" and sheet.variants["big-wolf"].tall is None


@pytest.mark.parametrize(
    "bad, words",
    [
        ({"of": "nobody", "name": "x"}, "nobody"),
        ({"of": "lord", "name": "x", "tint": "blue"}, "#rrggbb"),
        ({"of": "lord", "name": "x", "size": "huge"}, "huge"),
        ({"of": "lord", "name": ""}, "name"),
        ({"of": "lord", "name": "x", "file": "y.glb"}, "file"),
    ],
)
def test_a_wrong_variant_stops_the_sheet(roots, bad, words):
    with_variants(roots, {"odd": bad})
    with pytest.raises(casting.CastingError) as error:
        casting.load(roots, "vale")
    assert "odd" in str(error.value) and words in str(error.value)


def test_a_variant_id_may_not_be_a_figure_id_too(roots):
    with_variants(roots, {"lord": {"of": "ilona", "name": "x"}})
    with pytest.raises(casting.CastingError):
        casting.load(roots, "vale")


def test_adopt_writes_a_variants_entry_and_keeps_its_written_looks(roots):
    with_variants(roots)
    adopted_lord(roots)
    code, text = run(roots, "adopt", "vale", "pale-lord")
    assert code == 0 and "vale/pale-lord" in text
    assert catalog(roots)["vale/pale-lord"] == {
        "of": "vale/lord",
        "tall": 0.92,
        "tint": "#c4ccd8",
        "looks": PLACEHOLDER,
    }
    book = catalog(roots)
    book["vale/pale-lord"]["looks"] = "a pale, grey-blue lord"
    roots.catalog().write_text(json.dumps(book, indent=1) + "\n")
    assert run(roots, "adopt", "vale", "pale-lord")[0] == 0
    assert catalog(roots)["vale/pale-lord"]["looks"] == "a pale, grey-blue lord"
    assert catalog(roots)["vale/lord"]["file"] == "art/models/vale/lord.rigged.glb"  # the model's entry as it was


def test_adopt_stops_a_variant_whose_model_is_not_adopted_yet(roots):
    with_variants(roots)
    code, text = run(roots, "adopt", "vale", "big-wolf")
    assert code == 1 and "adopt vale wolf" in text
    assert "vale/big-wolf" not in catalog(roots)


def test_plan_lists_a_variant_with_nothing_to_pay(roots, web):
    with_variants(roots)
    code, text = run(roots, "plan", "vale", web=web)
    assert code == 0 and web.calls == []
    pale = next(line for line in text.splitlines() if line.strip().startswith("pale-lord"))
    assert "variant of lord" in pale and "nothing to pay" in pale and "to adopt" in pale
    _, text = run(roots, "plan", "vale", "pale-lord")
    assert "variant of lord" in text and "Left to pay: 0 pictures" in text


def test_the_paid_commands_refuse_a_variant(roots):
    with_variants(roots)
    code, text = run(roots, "paint", "vale", "pale-lord", "--yes", "words", "--cap", "$0.10")
    assert code == 2 and "variant of lord" in text
