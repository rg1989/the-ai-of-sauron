"""act_drive's CATCH (tools/playthrough/catch_note.py): the screens are shot once, the first time a calm note with
the words shows; with no words nothing watches; a note that never shows shoots nothing. No screen, no network."""

from tools.playthrough import catch_note


class Screen:
    """eye(...) as act_drive's: the notes the page shows, one answer per look."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.asked = []

    def __call__(self, *args, timeout=30):
        self.asked.append(args)
        return self.answers.pop(0) if self.answers else "[]"


def test_the_first_note_with_the_words_is_shot_once(monkeypatch):
    monkeypatch.setattr(catch_note, "EVERY", 0.0)
    screen = Screen("[]", '["Difficulty: Story"]', '["Krug\'s mishap: hurt, 1 HP lost"]', '["Krug\'s mishap"]')
    shots = []
    catcher = catch_note.watch("Mishap", screen, 9426, lambda: shots.append("shot"))
    catcher.finish()
    assert shots == ["shot"] and "hurt, 1 HP lost" in catcher.caught
    assert screen.asked[0] == ("eval", catch_note.NOTES_JS, "9426")


def test_no_words_watch_nothing():
    assert catch_note.watch("", Screen(), 9426, lambda: None) is None


def test_a_note_that_never_shows_shoots_nothing(monkeypatch):
    monkeypatch.setattr(catch_note, "EVERY", 0.0)
    shots = []
    catcher = catch_note.watch("mishap", Screen(), 9426, lambda: shots.append("shot"), until=0.05)
    catcher.finish(grace=1.0)
    assert shots == [] and catcher.caught == ""
