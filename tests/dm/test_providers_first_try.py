"""The early cut of the first attempt (game/dm/providers/base.py): only GLM, the flat-price brain it was tuned on,
cuts its first try at FIRST_TRY seconds and asks again. A paid provider is never cut early: the request it dropped
would still be billed. A bad address is not tried twice. Scripted HTTP stand-in, a clock that does not move."""

import http.client

import pytest

from game.dm.providers import claude, glm
from game.dm.providers.base import DEADLINE, FIRST_TRY, BrainError
from tests.dm.test_providers_claude import answer
from tests.dm.test_providers_fakes import GOOD


class Slow:
    """Answers only when the caller waits long enough (25 s): a shorter timeout times out, like a slow provider."""

    def __init__(self):
        self.timeouts = []

    def __call__(self, url, body, headers, timeout):
        self.timeouts.append(timeout)
        if timeout < 25:
            raise TimeoutError("timed out")
        return answer()


def still():
    return 0.0


def test_a_paid_provider_waits_the_whole_deadline_on_its_first_try():
    post = Slow()
    asker = claude.ClaudeAsker(key="test-key", model="claude-opus-5-5", post=post, pause=0, clock=still)
    assert asker.reply("S", "U") == GOOD
    assert post.timeouts == [DEADLINE]


def test_glm_still_cuts_its_first_try_and_asks_again():
    post = Slow()
    asker = glm.GlmAsker(key="test-key", post=post, pause=0, clock=still)
    assert asker.reply("S", "U") == GOOD
    assert post.timeouts == [FIRST_TRY, DEADLINE]


def test_a_bad_address_is_not_asked_twice():
    calls = []

    def post(url, body, headers, timeout):
        calls.append(url)
        raise http.client.InvalidURL("nonnumeric port: 'x'")

    asker = glm.GlmAsker(key="test-key", post=post, pause=0, clock=still)
    with pytest.raises(BrainError, match="nonnumeric port"):
        asker.reply("S", "U")
    assert len(calls) == 1


def test_a_longer_reply_is_never_cut_early():
    """A whole scene takes 17 to 40 s (docs/notes/loose-ends.md): with `room` asked, GLM's first try waits too."""
    post = Slow()
    asker = glm.GlmAsker(key="test-key", post=post, pause=0, clock=still)
    assert asker.reply("S", "U", room=8000) == GOOD
    assert post.timeouts == [DEADLINE]
