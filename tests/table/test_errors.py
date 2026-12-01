"""A refusal carries the HTTP status and the reason a player reads."""

from game.table.errors import Refused


def test_a_refusal_has_a_status_and_a_reason():
    refused = Refused(409, "The DM is thinking.")
    assert refused.status == 409
    assert refused.reason == "The DM is thinking."
    assert str(refused) == "The DM is thinking."
    assert isinstance(refused, Exception)
