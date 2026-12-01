"""The narration lint, part 4: invented names that hid in headings, first words and inversions (findings 3, 9)."""

from tests.dm.fixtures import has, narrate, spoken

# Ways round the name rule that are closed now (finding 3)


def test_a_name_called_out_after_a_comma_is_judged():
    assert has(spoken("nib", "Run, Scratch!"), "'Scratch'")
    assert has(spoken("gorp", "Hello, Bob!"), "'Bob'")


def test_a_short_all_capitalised_clause_is_not_a_heading_by_itself():
    assert has(narrate("Enter Scratch."), "'Scratch'")


def test_a_first_word_introduced_with_a_comma_and_an_article_is_a_name():
    assert has(narrate("Scratch, a kobold, waves from the bush."), "'Scratch'")
    assert has(narrate("Bob, the baker's boy, hands Roman a pie."), "'Bob'")


def test_a_chapter_heading_and_its_title_are_still_fine():
    assert spoken("folio", "Chapter Four: The Great Pie Rescue. Onward!") == []


def test_a_first_word_that_is_an_adverb_with_a_comma_is_fine():
    assert narrate("Suddenly, the wind picks up.") == []
    assert narrate("Meanwhile, the kobolds whisper.") == []
    assert narrate("Overhead, a gull cries.") == []


# Storybook inversions and common nouns that start a sentence (finding 9)


def test_an_inversion_is_not_a_name():
    assert narrate("Up jumps Nib!") == []
    assert narrate("Out runs Gorp, squeaking.") == []


def test_a_common_word_before_a_verb_is_not_a_name():
    assert narrate("Quick steps patter on the cobbles.") == []
    assert narrate("Little paws scurry past.") == []


def test_a_word_the_content_uses_in_lower_case_is_not_a_name():
    # "bunting" is written in lower case in the fixture's overview text
    assert narrate("Bunting snaps over Well Lane.") == []


def test_curly_apostrophe_contractions_and_single_quoted_speech_pass():
    assert spoken("nib", "Well, I’m not sure about that.") == []
    assert spoken("nib", "And I’ll tell you why!") == []
    assert narrate("Nib whispers, 'Perhaps we should go.'") == []
    assert narrate("Nib whispers, ‘Perhaps we should go.’") == []
