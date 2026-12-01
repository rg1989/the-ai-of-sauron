"""A scripted decider for tests, like game/dm/fake.py: no test calls the network."""

import copy


class FakeDecider:
    """ask() records the call and pops the next scripted answers dict; an exception in the list (or an empty list)
    is a failed call: None, as the real decider gives."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.calls: list[tuple[str, object, dict]] = []

    def ask(self, model: str, state, questions: dict):
        self.calls.append((model, copy.deepcopy(state), copy.deepcopy(questions)))
        if not self.answers:
            return None
        out = self.answers.pop(0)
        if isinstance(out, BaseException):
            return None
        return copy.deepcopy(out)
