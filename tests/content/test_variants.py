"""A figure may be a variant of another (docs/contracts.md 1.4): the same model with its own size, height and tint.
The loader resolves it; the content check (game/content/check_variants.py) refuses a bad one and the placeholder
looks the figure tool writes."""

from game.content.check import check
from game.content.load import load
from game.content.variants import resolve
from tests.content.conftest import edit

FIGURES = ("catalog", "figures.json")
PLACEHOLDER = "LOOK AT THE MODEL AND WRITE THIS"


def add_figures(tree, **entries):
    edit(tree[0].joinpath(*FIGURES), lambda figures: figures.update(entries))


def problems(tree) -> list[str]:
    return check(load(tree[0]), tree[1])


def about(found: list[str], key: str) -> list[str]:
    return [p for p in found if key in p]


PALE = {"of": "kobold", "tall": 0.9, "tint": "#c8d2dc", "looks": "a pale kobold"}


def test_a_variant_takes_its_model_from_the_entry_it_names():
    figures = {
        "kobold": {"file": "k.glb", "front": 270, "size": "small", "tall": 1.0, "clips": ["idle"], "looks": "red"},
        "pale": dict(PALE),
    }
    out = resolve(figures)
    assert out["pale"] == {
        "file": "k.glb",
        "front": 270,
        "size": "small",
        "tall": 0.9,
        "clips": ["idle"],
        "tint": "#c8d2dc",
        "looks": "a pale kobold",
        "of": "kobold",
    }
    assert out["kobold"] == figures["kobold"]  # the entry it is of is not changed
    assert "tint" not in figures["kobold"] and "file" not in figures["pale"]  # nor the catalogue read


def test_a_variant_that_cannot_be_resolved_stays_as_written():
    figures = {"a": {"file": "a.glb"}, "b": {"of": "a", "looks": "b"}, "c": {"of": "b", "looks": "c"}}
    figures["d"] = {"of": "nobody", "looks": "d"}
    out = resolve(figures)
    assert out["c"] == figures["c"] and out["d"] == figures["d"]


def test_the_loader_resolves_a_variant_and_a_person_of_it_gets_its_looks(tree):
    add_figures(tree, pale=PALE)
    content = load(tree[0])
    pale = content.figures["pale"]
    assert pale["file"] == "art/models/kobold.rigged.glb" and pale["bones"] == {"right": "R_Hand"}
    assert pale["tall"] == 0.9 and pale["tint"] == "#c8d2dc" and pale["of"] == "kobold"


def test_a_good_variant_is_sound(tree):
    add_figures(tree, pale=PALE)
    assert problems(tree) == []


def test_a_tint_on_any_entry_is_sound_when_it_is_a_colour(tree):
    edit(tree[0].joinpath(*FIGURES), lambda figures: figures["kobold"].update(tint="#ffeedd"))
    assert problems(tree) == []


def test_a_variant_of_a_variant_is_a_problem(tree):
    add_figures(tree, pale=PALE, paler={"of": "pale", "looks": "a paler kobold"})
    found = about(problems(tree), "paler")
    assert any("pale" in p and "variant" in p for p in found), found


def test_a_variant_of_an_entry_that_does_not_exist_is_a_problem(tree):
    add_figures(tree, ghost={"of": "nobody", "looks": "a ghost"})
    assert any("nobody" in p for p in about(problems(tree), "ghost"))


def test_a_variant_with_a_file_of_its_own_is_a_problem(tree):
    add_figures(tree, pale={**PALE, "file": "art/models/book.glb", "clips": []})
    found = about(problems(tree), "pale")
    assert any("file" in p and "clips" in p for p in found), found


def test_a_tint_that_is_not_a_colour_is_a_problem(tree):
    add_figures(tree, pale={**PALE, "tint": "pale blue"})
    found = about(problems(tree), "pale")
    assert any("tint" in p and "#rrggbb" in p for p in found), found
    edit(tree[0].joinpath(*FIGURES), lambda figures: figures["kobold"].update(tint="#fff"))
    assert any("tint" in p for p in about(problems(tree), "kobold"))


def test_a_variant_without_looks_is_a_problem(tree):
    add_figures(tree, pale={"of": "kobold", "tall": 0.9})
    assert any("looks" in p for p in about(problems(tree), "pale"))


def test_the_figure_tools_placeholder_looks_is_a_problem(tree):
    edit(tree[0].joinpath(*FIGURES), lambda figures: figures["book"].update(looks=PLACEHOLDER))
    found = about(problems(tree), "book")
    assert len(found) == 1 and "looks" in found[0] and "three sides" in found[0], found
    add_figures(tree, pale={**PALE, "looks": PLACEHOLDER})
    assert any("looks" in p for p in about(problems(tree), "pale"))
