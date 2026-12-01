"""A story card and a hero's portrait work for any campaign (game/content/check_cards.py): every act names a cover
that exists, and every ready hero has a portrait file (its own `portrait`, else today's folder,
art/portraits/runaway-bestiary/<id>.jpg). On a content tree in tmp_path, and on the real content."""

from game.content import check_cards
from game.content.load import load
from tests.content.conftest import edit, write_jpg
from tests.content.test_check import change_act, one, problems
from tests.table.real_world import ROOT

REPO = ROOT.parent


def test_the_tree_and_the_real_content_have_a_cover_and_every_portrait():
    assert check_cards.problems(load(ROOT), REPO) == []


def test_an_act_without_a_cover_is_told_to_name_one(tree):
    change_act(tree, lambda act: act.pop("cover"))
    one(tree, "act test-act: no cover", "story card")
    change_act(tree, lambda act: act.update(cover=""))
    one(tree, "act test-act: no cover")


def test_a_cover_that_names_a_missing_file_is_refused(tree):
    change_act(tree, lambda act: act.update(cover="art/cutscenes/nowhere.jpg"))
    one(tree, "act test-act: cover art/cutscenes/nowhere.jpg is missing")


def test_a_ready_hero_without_its_portrait_file_is_refused(tree):
    (tree[1] / "art" / "portraits" / "runaway-bestiary" / "ann.jpg").unlink()
    one(tree, "hero ann: portrait art/portraits/runaway-bestiary/ann.jpg is missing")


def test_a_hero_may_name_its_own_portrait(tree):
    hero_file = tree[0] / "heroes" / "ann.json"
    edit(hero_file, lambda hero: hero.update(portrait="art/portraits/vale/ann.jpg"))
    one(tree, "hero ann: portrait art/portraits/vale/ann.jpg is missing")
    write_jpg(tree[1] / "art" / "portraits" / "vale" / "ann.jpg")
    assert problems(tree) == []
    edit(hero_file, lambda hero: hero.update(portrait=7))
    one(tree, "hero ann: portrait is a file under the project root")
