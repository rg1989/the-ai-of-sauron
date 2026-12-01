"""A long line is voiced as sentence clips (docs/notes/voice.md: Kokoro runs at about 0.5x real time while the Mac
is busy, so a long DM line waited for its whole synthesis before the first sound). Split after . ! ? or ... and a
space; short pieces join until a clip has 60 characters or more; a tiny tail joins the clip before it."""

from game.voice.clips import MIN_CLIP, split

LONG = (
    "Folio flutters over the well rope, pages rustling thoughtfully. A guide, dear Roman? "
    "Alas, none in sight. Only this rope, this pie, and my excellent spine!"
)


def test_a_short_line_is_one_clip():
    assert split("Unhand that crust!") == ["Unhand that crust!"]
    assert split("") == []


def test_a_long_line_splits_at_sentences_into_clips_of_sixty_or_more():
    clips = split(LONG)
    assert len(clips) == 2
    assert clips[0] == "Folio flutters over the well rope, pages rustling thoughtfully."
    assert all(len(c) >= MIN_CLIP for c in clips[:-1])
    assert " ".join(clips) == LONG


def test_short_sentences_join_until_sixty_and_a_tiny_tail_joins_the_clip_before():
    first = "Oh! Oh no. The pies! Someone took every single pie from the windowsill, and the jam too."
    assert split(f"{first} Run, all of you, run as fast as you can!") == [
        first,
        "Run, all of you, run as fast as you can!",
    ]
    assert split(f"{first} Run!") == [f"{first} Run!"]


def test_ellipses_and_the_one_letter_ellipsis_end_a_sentence():
    text = "Nina's voice rings down Well Lane, bright as a bell at noon... and nothing answers. " + (
        "Then a pigeon-shaped page flutters past the old well, and is gone… The lane is quiet again."
    )
    clips = split(text)
    assert clips[0].endswith("noon... and nothing answers.")
    assert " ".join(clips) == text and len(clips) == 2


def test_no_split_inside_a_word_or_a_number_and_tags_stay_whole():
    text = "Mr. Quillfeather counted 3.5 pies <short pause> and sighed. It was not enough pie for anyone at all."
    clips = split(text)
    assert " ".join(clips) == text
    assert all("<short" not in c or "pause>" in c for c in clips)
