"""In a mature act every character is an adult (docs/notes/mature.md): a plain word check of each person's persona,
looks, knows and romance texts for a child's word or an age under eighteen.

    problems(content) -> [problem]     one for each text that says one (its first such word)
    child_word(text) -> str | None     the first such word as written, or None

What it cannot catch: an age told any other way ("not yet of age", "her first season at court", "barely grown",
"in short skirts"), a child told by a role word ("the miller's little one", "a pupil", "an infant", "the baby"),
a picture or a model that looks young, a number in a word it does not know ("ten and six years"), and anything the
DM invents in play (the prompt's fixed rule "every character is an adult" is the only guard there). It may refuse
a harmless word ("kid gloves", "a girl's name"): write it another way.
"""

import re

from game.content.model import Content, Person

CHILD_WORDS = (
    "child children childish childlike kid kids boy boys boyish girl girls girlish schoolboy schoolgirl schoolboys "
    "schoolgirls teen teens teenage teenaged teenager teenagers underage youngster youngsters"
).split()
YOUNG_NUMBERS = (
    "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen".split()
)
NUMBER = rf"\d{{1,2}}|{'|'.join(YOUNG_NUMBERS)}"
CHILD = re.compile(rf"\b(?:{'|'.join(CHILD_WORDS)})\b", re.IGNORECASE)
YEARS = re.compile(rf"\b(?P<n>{NUMBER})(?:-years?-old|[\s-]+(?:years?|yrs?|winters?|summers?))\b", re.IGNORECASE)
AGED = re.compile(rf"\b(?:aged?|age of)\s+(?P<n>{NUMBER})\b", re.IGNORECASE)


def problems(content: Content) -> list[str]:
    out = []
    for person in content.act.people.values():
        for field, text in _texts(person):
            word = child_word(text)
            if word:
                out.append(
                    f"{person.id}: a mature act has only adults, and its {field} says {word!r}: "
                    "write every character as an adult"
                )
    return out


def _texts(person: Person) -> list[tuple[str, str]]:
    found = [("persona", person.persona), ("looks", person.looks), ("knows", " ".join(map(str, person.knows)))]
    romance = person.romance if isinstance(person.romance, dict) else {}
    found += [(f"romance {key}", romance.get(key)) for key in ("draws", "refuses")]
    return [(field, text) for field, text in found if isinstance(text, str) and text]


def child_word(text: str) -> str | None:
    hits = [match for match in (CHILD.search(text), _young(YEARS, text), _young(AGED, text)) if match]
    if not hits:
        return None
    return min(hits, key=lambda match: match.start()).group(0)


def _young(pattern: re.Pattern, text: str):
    for match in pattern.finditer(text):
        number = match.group("n").lower()
        if not number.isdigit() or int(number) < 18:
            return match
    return None
