"""The turn prompt's PEOPLE HERE part (lesson 51): an act with "brief": "near" tells the DM what the people near the
heroes know and keep secret (game/dm/prompt_people.py). An act without it gets the turn prompt it always had."""

from dataclasses import replace

from game.dm import prompt_people
from game.dm.prompt import turn_prompt
from tests.dm.fixtures import CONTENT, PEOPLE, make_game

FOLIO = replace(
    PEOPLE["folio"],
    persona="The Grand Bestiary itself: a talking book, bossy and proud. Talks in chapters (Chapter One...).",
    knows=("Every creature of the Downs has a page in him.", "Nib took the pies to the Underburrow."),
    secrets=("He sneezed on purpose, to be read again.",),
)
FOLIO_HEAD = "- folio (1 square from the nearest hero): Folio. The Grand Bestiary itself"
QUILL = replace(PEOPLE["quillfeather"], knows=("The Bestiary was last read a hundred years ago.",))


def brief_content(**people):
    cast = {**CONTENT.act.people, "folio": FOLIO, "quillfeather": QUILL, **people}
    return replace(CONTENT, act=replace(CONTENT.act, brief="near", people=cast))


def test_an_act_without_brief_has_no_people_part():
    game = make_game()
    plain = replace(CONTENT, act=replace(CONTENT.act, people={**CONTENT.act.people, "folio": FOLIO}))
    assert prompt_people.part(game, plain) == ""
    assert "PEOPLE HERE" not in turn_prompt(game, plain, ("roman", "Hello"))


def test_the_part_names_the_people_near_with_their_whole_persona_knows_and_secrets():
    text = prompt_people.part(make_game(), brief_content())
    assert text.startswith("PEOPLE HERE")
    assert prompt_people.TRUTH in text
    assert text.count(prompt_people.TRUTH) == 1
    assert FOLIO.persona in text
    assert "Every creature of the Downs has a page in him." in text
    assert "Nib took the pies to the Underburrow." in text
    assert "He sneezed on purpose, to be read again." in text
    assert prompt_people.SECRET in text


def test_the_part_stands_in_the_turn_prompt_after_the_board():
    text = turn_prompt(make_game(), brief_content(), ("roman", "Hello"))
    assert text.index("BOARD") < text.index("PEOPLE HERE") < text.index("LAST LINES")


def test_the_nearest_comes_first_and_heroes_are_never_listed():
    text = prompt_people.part(make_game(), brief_content())
    quill = "- quillfeather (7 squares from the nearest hero): Professor Barnaby Quillfeather. The absent"
    assert text.index(FOLIO_HEAD) < text.index(quill)
    assert "- roman" not in text and "- nina" not in text


def test_nobody_farther_than_eight_squares_is_listed():
    game = make_game()
    game.figures["quillfeather"].cell = (0, 0)  # 15 squares from Roman, 10 from Nina
    text = prompt_people.part(game, brief_content())
    assert "quillfeather" not in text
    game.figures["quillfeather"].cell = (2, 8)  # 7 squares from Roman
    assert "quillfeather" in prompt_people.part(game, brief_content())


def test_nobody_out_of_sight_is_listed(monkeypatch):
    game = make_game()
    seen = {"roman", "nina", "nib", "gorp", "quillfeather"}
    monkeypatch.setattr(prompt_people.sight, "in_sight", lambda g, c: seen)
    assert "folio" not in prompt_people.part(game, brief_content())


def test_at_most_four_people():
    game = make_game()
    game.figures["snikk"].zone, game.figures["snikk"].cell = "thimblewick", (12, 15)
    text = prompt_people.part(game, brief_content())
    assert text.count("\n- ") == prompt_people.MOST == 4
    assert "- snikk" in text and "quillfeather" not in text  # the farthest of five is left out


def test_a_long_list_drops_the_farthest_person_whole():
    long_knows = tuple(f"Fact number {n} about the old well, written in full." for n in range(150))
    quill = replace(QUILL, knows=long_knows)
    game = make_game()
    text = prompt_people.part(game, brief_content(quillfeather=quill))
    assert len(text) <= prompt_people.LIMIT
    assert "quillfeather" not in text  # the farthest went first
    assert FOLIO_HEAD in text
    for line in text.splitlines():
        assert not line.endswith("...")  # no sentence is cut in half


def test_the_nearest_stays_even_alone_past_the_limit():
    huge = replace(FOLIO, knows=tuple(f"Fact number {n}, a long sentence about the Downs." for n in range(200)))
    text = prompt_people.part(make_game(), brief_content(folio=huge))
    assert FOLIO_HEAD in text
    assert "Fact number 199, a long sentence about the Downs." in text


def test_a_person_with_nothing_written_has_the_persona_only():
    text = prompt_people.part(make_game(), brief_content())
    gorp = next(block for block in text.split("\n- ") if block.startswith("gorp"))
    assert "Nib's nervous cousin." in gorp
    assert "KNOWS" not in gorp and "SECRETS" not in gorp


def test_the_people_part_does_not_count_against_the_system_prompt():
    from game.dm.prompt import system_prompt

    told = brief_content()
    assert system_prompt(told) == system_prompt(replace(told, act=replace(told.act, brief="")))
