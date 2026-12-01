"""What a command of the music tool works with: its roots, the web (the figure tool's only network door), the
environment (the Gemini key), where it prints and the time for the spend file. Tests replace every one."""

import os
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from tools.figures.web import RealWeb, Web
from tools.music.roots import Roots


def _now() -> str:
    return time.strftime("%Y-%m-%d %H:%M")


@dataclass
class Deps:
    roots: Roots
    web: Web | None = field(default_factory=RealWeb)
    env: Mapping[str, str] = field(default_factory=lambda: os.environ)
    say: Callable[[str], None] = print
    now: Callable[[], str] = _now

    @classmethod
    def default(cls) -> "Deps":
        return cls(roots=Roots.default())
