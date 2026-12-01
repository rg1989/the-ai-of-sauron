"""The tally hook of every provider (game/dm/providers/base.py): each answer the provider bills is told to
tally(name, model, input, output, cached) once, also an answer that does not parse; a provider made with no tally
counts nothing. The game gives Gemini's answers to the spend ledger (game/usage/gemini_spend.py)."""

from game.dm import providers
from tests.dm.test_providers_fakes import GOOD, Post
from tests.dm.test_providers_gemini import answer


def test_each_billed_answer_is_told_to_the_tally():
    told = []
    post = Post({"candidates": []}, answer())  # the first does not parse: billed all the same
    asker = providers.make(
        "gemini", "test-key", "gemini-3.8-flash", "", post=post, pause=0, tally=lambda *a: told.append(a)
    )
    assert asker.reply("S", "U") == GOOD
    assert told == [("gemini", "gemini-3.8-flash", 0, 0, 0), ("gemini", "gemini-3.8-flash", 700, 40, 0)]


def test_a_provider_with_no_tally_counts_nothing():
    asker = providers.make("gemini", "test-key", "", "", post=Post(answer()), pause=0)
    assert asker.reply("S", "U") == GOOD
