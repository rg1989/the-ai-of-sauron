"""What a command of the figure tool works with: its roots, the web, the environment (the API keys), where it
prints, how it waits, the time for the spend file and how it runs gltf-transform. Tests replace every one."""

import os
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from tools.figures.roots import Roots
from tools.figures.shrink import run_command
from tools.figures.web import RealWeb, Web


def _now() -> str:
    return time.strftime("%Y-%m-%d %H:%M")


@dataclass
class Deps:
    roots: Roots
    web: Web | None = field(default_factory=RealWeb)
    env: Mapping[str, str] = field(default_factory=lambda: os.environ)
    say: Callable[[str], None] = print
    sleep: Callable[[float], None] = time.sleep
    now: Callable[[], str] = _now
    runner: Callable[[list[str]], tuple[int, str]] = run_command

    @classmethod
    def default(cls) -> "Deps":
        return cls(roots=Roots.default())
