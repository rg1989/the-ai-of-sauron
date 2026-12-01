"""How a beaten creature leaves the story (game/rules/defeat.py, game/rules/catch.py): the act's `defeat` setting.

catch (the default, the Dappled Downs): at 0 HP, befriended or tricked, it is caught and its kind's page is home.
slay: at 0 HP it is slain; laid to rest (befriend) or tricked it is rested; no page is ever home.
"""

from game.rules import defeat
from game.rules.catch import catch
from tests.table.act_rules import act_content, slay_content
from tests.table.real_world import real_content, real_game


def test_the_default_act_catches_and_brings_the_page_home():
    game = real_game()
    events = catch(game, real_content(), "nib")
    assert events == [("drop", "g1"), ("drop", "g2"), ("caught", "nib")]
    assert game.figures["nib"].status == "caught" and game.pages == ["kobold"]


def test_a_slay_act_slays_at_zero_and_no_page_comes_home():
    game = real_game()
    events = catch(game, slay_content(), "nib", how="beat")
    assert events == [("drop", "g1"), ("drop", "g2"), ("slain", "nib")]
    assert game.figures["nib"].status == "slain" and game.pages == []
    assert len(game.ground) == 2  # it drops what it holds, as a caught one does


def test_a_slay_act_rests_a_creature_laid_to_rest_or_tricked():
    for how in ("befriend", "trick"):
        game = real_game()
        events = catch(game, slay_content(), "gorp", how=how)
        assert events[-1] == ("rested", "gorp") and game.figures["gorp"].status == "rested"
        assert game.pages == []


def test_an_act_that_names_no_defeat_is_a_catch_act():
    assert defeat.mode(real_content()) == "catch"
    assert defeat.mode(act_content(defeat="slay")) == "slay"
    assert defeat.status_of("catch", "trick") == "caught"
    assert defeat.status_of("slay", "beat") == "slain" and defeat.status_of("slay", "trick") == "rested"


def test_caught_slain_and_rested_are_gone_for_good():
    game = real_game()
    for status in ("caught", "slain", "rested"):
        game.figures["nib"].status = status
        assert defeat.gone(game.figures["nib"])
    game.figures["nib"].status = "here"
    assert not defeat.gone(game.figures["nib"])


def test_the_words_of_a_slay_act_say_nothing_of_pages():
    for key, text in defeat.words("slay").items():
        assert key == "capture" or "page" not in text.lower()  # capture: the refusal of a burst told anyway
    for status in ("slain", "rested"):
        for text in defeat.said(status).values():
            assert "page" not in text.lower()
    assert defeat.words("slay")["act"].startswith("lay it to rest (by its name and what it left undone")
    assert defeat.said("slain")["how"].format(name="Nib") == "Nib is dead."
    assert defeat.said("rested")["how"].format(name="Nib") == "Nib is at rest."
    assert defeat.said("caught")["how"].format(name="Nib") == "Nib was caught: its page is home."
