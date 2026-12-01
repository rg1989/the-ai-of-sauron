"""An act's mature setting in data (docs/notes/mature.md): `rating`, `mature` lines and a person's `romance` load, and
the check holds them (game/content/check_mature.py), on a content tree in tmp_path. An act that names none of them
loads with none and has no problem."""

from game.content import check_mature
from game.content.load import load
from tests.content.conftest import write_jpg
from tests.content.test_check import change_act, problems

CARD = "interlude-inn-room"


def folio(act) -> dict:
    return next(person for person in act["people"] if person["id"] == "folio")


def romance(**changes) -> dict:
    return {"draws": "a steady hand and a kind word", "pace": "slow", "refuses": "cruelty", "card": CARD, **changes}


def mature(tree, **person):
    """The tree's act rated mature, Folio courted, the interlude card painted."""
    write_jpg(tree[1] / "art" / "cutscenes" / "test-act" / f"{CARD}.jpg")

    def change(act):
        act["rating"] = "mature"
        folio(act)["romance"] = romance()
        folio(act).update(person)

    change_act(tree, change)


def found(tree) -> list[str]:
    return check_mature.problems(load(tree[0]), tree[1])


def test_an_act_without_a_rating_loads_with_none(tree):
    act = load(tree[0]).act
    assert act.rating == "" and act.mature == ()
    assert all(person.romance is None for person in act.people.values())
    assert found(tree) == []


def test_a_mature_act_loads_its_rating_lines_and_romance(tree):
    mature(tree)
    change_act(tree, lambda act: act.update(mature=["Sabine's charm is a question, never an order."]))
    act = load(tree[0]).act
    assert act.rating == "mature"
    assert act.mature == ("Sabine's charm is a question, never an order.",)
    assert act.people["folio"].romance == romance()
    assert problems(tree) == []


def test_a_rating_is_mature_or_left_out(tree):
    change_act(tree, lambda act: act.update(rating="adult"))
    assert found(tree) == ["act test-act: the rating is \"mature\" or left out, not 'adult'"]


def test_mature_lines_are_texts_of_a_mature_act(tree):
    change_act(tree, lambda act: act.update(mature=["A line."]))
    assert found(tree) == ['act test-act: mature lines are for a mature act: add "rating": "mature" or leave them out']
    mature(tree)
    change_act(tree, lambda act: act.update(mature=["A line.", "  ", 3]))
    assert found(tree) == [
        "act test-act: mature line 2 is empty: write it or leave it out",
        "act test-act: mature line 3 is a text, not 3",
    ]
    change_act(tree, lambda act: act.update(mature="A line."))
    assert found(tree) == ["act test-act: mature is a list of lines, not 'A line.'"]


def test_romance_is_for_a_mature_act(tree):
    change_act(tree, lambda act: folio(act).update(romance=romance()))
    assert found(tree) == ['folio: romance is for a mature act: add "rating": "mature" to the act or leave it out']


def test_a_romance_is_written_whole(tree):
    mature(tree)
    change_act(tree, lambda act: folio(act).update(romance=romance(draws=" ", pace="fast", refuses=2)))
    assert found(tree) == [
        "folio: romance draws is empty: write what draws them to someone",
        "folio: romance pace is slow, steady or quick, not 'fast'",
        "folio: romance refuses is a text (what they will not do or accept), not 2",
    ]
    change_act(tree, lambda act: folio(act).update(romance="yes"))
    assert found(tree) == ["folio: romance is an object {draws, pace, refuses, jealous_of, card}, not 'yes'"]


def test_whom_a_person_is_jealous_of_is_a_person_of_the_act(tree):
    mature(tree)
    change_act(tree, lambda act: folio(act).update(romance=romance(jealous_of=["nib", "ghost", "folio"])))
    assert found(tree) == [
        "folio: romance jealous_of names ghost, who is not a person of the act",
        "folio: romance jealous_of names folio itself",
    ]
    change_act(tree, lambda act: folio(act).update(romance=romance(jealous_of="nib")))
    assert found(tree) == ["folio: romance jealous_of is a list of person ids, not 'nib'"]


def test_the_romance_card_is_painted(tree):
    mature(tree)
    change_act(tree, lambda act: folio(act).update(romance=romance(card="interlude-attic")))
    assert found(tree) == ["folio: romance card art/cutscenes/test-act/interlude-attic.jpg is missing"]
    change_act(tree, lambda act: folio(act).update(romance=romance(card="")))
    assert found(tree) == ["folio: romance card is empty: name an interlude card (art/cutscenes/test-act/<card>.jpg)"]


def test_a_mature_act_has_no_child_in_it(tree):
    for text, word in (
        ("Folio, a flying book who speaks like a little girl.", "girl"),
        ("Folio, a schoolboy's book.", "schoolboy"),
        ("Folio, a book that is 16 years old.", "16 years"),
        ("Folio, a book aged 12.", "aged 12"),
        ("Folio, a fifteen-year-old book.", "fifteen-year-old"),
        ("Folio, who reads to the children.", "children"),
    ):
        mature(tree, persona=text)
        assert found(tree) == [
            f"folio: a mature act has only adults, and its persona says {word!r}: write every character as an adult"
        ], text


def test_the_adult_check_reads_looks_and_knows(tree):
    mature(tree, looks="a book with a boy's name inked on it", knows=["She was seventeen years old then."])
    assert found(tree) == [
        "folio: a mature act has only adults, and its looks says 'boy': write every character as an adult",
        "folio: a mature act has only adults, and its knows says 'seventeen years': write every character as an adult",
    ]


def test_grown_numbers_and_words_pass(tree):
    mature(tree, persona="Folio, a book of forty years, 18 years bound, aged 300, who calls Ann 'my boyo'.")
    assert found(tree) == []


def test_a_plain_act_is_not_read_for_ages(tree):
    change_act(tree, lambda act: folio(act).update(persona="Folio, a book that reads to the children."))
    assert found(tree) == []
