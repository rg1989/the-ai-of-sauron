"""The scripted HTTP stand-in every provider test uses (no test calls a network). No tests of its own."""

import urllib.error

GOOD = {"steps": [{"say": {"by": "narrator", "text": "Hello.", "mood": "warm"}}], "uses_action": False}


class Post:
    """A scripted transport: each call pops the next answer (a dict), raises it (an exception) or calls it."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.calls = []

    def __call__(self, url, body, headers, timeout):
        self.calls.append({"url": url, "body": body, "headers": headers, "timeout": timeout})
        answer = self.answers.pop(0)
        if isinstance(answer, BaseException):
            raise answer
        if callable(answer):
            return answer(url, body, headers, timeout)
        return answer


def http_error(code):
    return urllib.error.HTTPError("https://x", code, "boom", {}, None)
