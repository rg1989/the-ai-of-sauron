"""FakeDecider: scripted answers for every package's tests (no network)."""

from game.decide.fake import FakeDecider


def test_it_pops_answers_in_order_and_records_the_calls():
    fake = FakeDecider({"q": {"choice": "a0"}}, {"q": {"choice": "a1"}})
    assert fake.ask("clef-flash", "state", {"q": {}}) == {"q": {"choice": "a0"}}
    assert fake.ask("clef", {"s": 1}, {"q": {}}) == {"q": {"choice": "a1"}}
    assert [c[0] for c in fake.calls] == ["clef-flash", "clef"]
    assert fake.calls[1][1] == {"s": 1}


def test_an_exception_in_the_list_is_a_failed_call_and_an_empty_list_too():
    fake = FakeDecider(RuntimeError("down"))
    assert fake.ask("clef", "s", {}) is None
    assert fake.ask("clef", "s", {}) is None
    assert len(fake.calls) == 2


def test_a_returned_answer_is_a_copy():
    script = {"q": {"choice": "a0"}}
    fake = FakeDecider(script)
    fake.ask("clef", "s", {})["q"]["choice"] = "zz"
    assert script["q"]["choice"] == "a0"
