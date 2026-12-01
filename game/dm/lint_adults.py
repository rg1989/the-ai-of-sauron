"""In a mature act every character is an adult (docs/notes/mature.md; churchyard play1: the DM had a character say
"one pale child at a time"). A say, by anyone, that holds one of the child words of game/content/check_adults.py
is refused with the reason, as the other lint rules refuse a line. An age in years is not read here ("seven winters
ago" is a time, not an age); only the words that name a child. Outside a mature act nothing is refused.

    adult_problems(text, content) -> list[str]
"""

import re

from game.content.check_adults import CHILD_WORDS
from game.content.mature import is_mature
from game.content.model import Content

# Personality adjectives ("boyish grin", "childish excuse") pass in runtime dialogue; child-person nouns stay refused.
PERSONALITY = frozenset("childish boyish girlish".split())
RUNTIME_CHILD = re.compile(rf"\b(?:{'|'.join(w for w in CHILD_WORDS if w not in PERSONALITY)})\b", re.IGNORECASE)


def adult_problems(text: str, content: Content) -> list[str]:
    if not is_mature(content):
        return []
    found = RUNTIME_CHILD.search(text or "")
    if found is None:
        return []
    return [
        f"'{found.group(0)}': every character in this story is an adult, and nobody speaks of a child: say it "
        "another way, or leave it out."
    ]
