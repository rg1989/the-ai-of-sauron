"""The figure tool's only door to the network. Tests hand the tool a fake with the same two methods.

send(method, url, headers, data) -> bytes    one HTTP request; its answer's body
fetch(url) -> bytes                          a file (Tripo's result links die five minutes after the task ends)
"""

import urllib.request
from typing import Protocol

TIMEOUT = 300  # seconds: a 2K picture or a 4 MB model


class Web(Protocol):
    def send(self, method: str, url: str, headers: dict, data: bytes | None = None) -> bytes: ...

    def fetch(self, url: str) -> bytes: ...


class RealWeb:
    def send(self, method: str, url: str, headers: dict, data: bytes | None = None) -> bytes:
        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        with urllib.request.urlopen(request, timeout=TIMEOUT) as answer:
            return answer.read()

    def fetch(self, url: str) -> bytes:
        with urllib.request.urlopen(url, timeout=TIMEOUT) as answer:
            return answer.read()
