"""Sound tags and the cleanups around them (game/voice/tags.py), cases mined from the old tests/test_voices.py."""

from game.voice import tags


def test_clean_keeps_sound_tags_and_drops_stage_directions():
    text = "Oi! <quiets himself, forcing calm> Sit. <sigh> <short pause> Now."
    assert tags.clean(text) == "Oi! Sit. <sigh> <short pause> Now."


def test_a_line_keeps_one_pause_at_most_and_never_at_either_end():
    text = "<short pause> A deal is a deal. <short pause> And so. <short pause>"
    assert tags.clean(text) == "A deal is a deal. <short pause> And so."
    text = "Wait. <long pause> Then. <short pause> Now. <sigh>"
    assert tags.clean(text) == "Wait. <long pause> Then. Now. <sigh>"


def test_a_sigh_is_a_sound_not_a_pause():
    assert tags.clean("<sigh> Fine.") == "<sigh> Fine."


def test_clean_collapses_spaces_and_keeps_plain_text():
    assert tags.clean("  Hello   there.  ") == "Hello there."
    assert tags.clean("") == ""


def test_only_pauses_leave_nothing():
    assert tags.clean("<short pause> <long pause>") == ""


def test_whispers_sees_the_tag_in_any_case():
    assert tags.whispers("<Whispering> hi")
    assert tags.whispers("<whispers> hi")
    assert not tags.whispers("<sigh> hi")


def test_unwhisper_keeps_full_voice():
    style, text = tags.unwhisper("hushed, dreadful, slow", "<whispers> Run. <short pause> Now.")
    assert (style, text) == ("low, dreadful, slow", "Run. <short pause> Now.")
    assert tags.unwhisper("murmuring, breathy", "Hi.") == ("low, low", "Hi.")


def test_prepare_lets_a_whisper_through_only_when_allowed():
    mood, text = tags.prepare("hushed", "<whispers> The key is under the mat.", may_whisper=True)
    assert (mood, text) == ("hushed", "<whispers> The key is under the mat.")
    mood, text = tags.prepare("hushed", "<whispers> The key is under the mat.", may_whisper=False)
    assert (mood, text) == ("low", "The key is under the mat.")


def test_prepare_cleans_the_text():
    mood, text = tags.prepare("bright", "<grins> Hello. <short pause>", may_whisper=True)
    assert (mood, text) == ("bright", "Hello.")


def test_spoken_words_have_no_tags():
    assert tags.spoken("<laugh> Well. <short pause> Well, well.") == "Well. Well, well."


def test_pause_seconds_add_up_the_pause_tags():
    assert tags.pause_seconds("A. <short pause> B. <long pause> C.") == 0.4 + 0.9
    assert tags.pause_seconds("No pause.") == 0
