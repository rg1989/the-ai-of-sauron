"""The `chats` of the act's people (docs/decisions.md section 2a, docs/contracts.md 1.2).

    problems(content) -> [sentence]

An exchange is {"with": "<person id>" | "anyone", "lines": [2 to 4 lines]}: lines[0] by the person, then turn
about. `brushoffs` (said when it turns someone's chat down) and `snubbed` (said when its own is turned down or its
partner walks off) are single lines, checked the same way. Each line has words and at most LONGEST characters (a
bubble over a head). The lines name only what the DM's lint lets a line name (game/dm/lint_names.py): a
capitalised word is a person of the act, a place of a zone, a word of the catalogue or a title of the act's own
text. The first word of a sentence is capitalised anyway, so, as in the lint, it is judged only when it is used as
a name: introduced with a comma ("Bob, the baker's boy"), followed by a speaking or acting verb ("Bob says"), or
"Bob the <kind>". The companion and a figure kept still do not chat.
"""

from game.content.model import Content, Person
from game.dm.scene_words import act_text, catalogue_words, common_words, name_parts, title_words, zone_words
from game.dm.words import APPOSITIVE, BREAKS, WORD, bare, is_shouted, singular
from game.dm.words_who import ACTOR_VERBS, ALWAYS_CAPS, COMMON_STARTS, INVERSIONS, SPEAKING, STARTERS

LONGEST = 60  # characters of one line
LINES = (2, 4)
KEYS = {"with", "lines", "when", "until"}
ANYONE = "anyone"


def problems(content: Content) -> list[str]:
    words = _words(content)
    out = []
    for person in content.act.people.values():
        out += _said(person, "brushoff", person.brushoffs, words)
        out += _said(person, "snubbed", person.snubbed, words)
        if not person.chats:
            continue
        if person.id == content.act.companion:
            out.append(f"person {person.id}: the companion follows the party and does not chat")
            continue
        if person.life == ():
            out.append(f'person {person.id}: keeps still ("life": []) and does not chat')
            continue
        for n, exchange in enumerate(person.chats, start=1):
            out += [f"person {person.id}: chat {n}: {why}" for why in _exchange(content, person, exchange, words)]
    return out


def _said(person: Person, what: str, lines, words) -> list[str]:
    """Its `brushoffs` or `snubbed` lines: each one checked as a line of a chat."""
    out = []
    for n, line in enumerate(lines, start=1):
        out += [f"person {person.id}: {what} {n} {why}" for why in _line(line, words)]
    return out


def _words(content: Content) -> dict[str, set[str]]:
    """The words a capital may be, the words a sentence starts with that are never names, and the kinds."""
    names = {part for person in content.act.people.values() for part in name_parts(person.name)}
    places, possessors = zone_words(content)
    allowed = names | set(ALWAYS_CAPS) | title_words(act_text(content)) | places | possessors
    kinds = {
        singular(word.lower()) for kind, entry in content.kinds.items() for word in (kind, entry.get("name", kind))
    }
    return {
        "allowed": allowed | catalogue_words(content),
        "openers": common_words(content) | STARTERS | INVERSIONS | COMMON_STARTS,
        "kinds": kinds,
    }


def _exchange(content: Content, person: Person, exchange, words) -> list[str]:
    if not isinstance(exchange, dict):
        return ['an exchange is {"with", "lines"}']
    out = [f"unknown key {key!r} (a chat has with, lines)" for key in sorted(set(exchange) - KEYS)]
    out += _partner(content, person, exchange.get("with"))
    quest_ids = {q.get("id") for q in content.act.quests}
    for key in ("when", "until"):
        gate = exchange.get(key)
        if gate is not None:
            if not isinstance(gate, dict) or set(gate) != {"quest"} or gate["quest"] not in quest_ids:
                out.append(f"{key} must be {{'quest': '<quest id>'}} naming a quest of the act")
    lines = exchange.get("lines")
    if not isinstance(lines, list) or not LINES[0] <= len(lines) <= LINES[1]:
        count = len(lines) if isinstance(lines, list) else 0
        return [*out, f"has {count} lines; give {LINES[0]} to {LINES[1]}"]
    for n, line in enumerate(lines, start=1):
        out += [f"line {n} {why}" for why in _line(line, words)]
    return out


def _partner(content: Content, person: Person, wanted) -> list[str]:
    if wanted == ANYONE:
        return []
    if wanted == person.id:
        return [f"{person.id} cannot chat with itself"]
    if wanted not in content.act.people:
        return [f'with {wanted!r} is not a person of the act or "anyone"']
    return []


def _line(line, words) -> list[str]:
    if not isinstance(line, str) or not line.strip():
        return ["is empty"]
    if len(line) > LONGEST:
        return [f"has {len(line)} characters; at most {LONGEST}"]
    return [f"names '{name}', who is nobody of the act or the board" for name in _unknown_names(line, words)]


def _unknown_names(line: str, words: dict) -> list[str]:
    found = []
    for piece in BREAKS.split(line):
        clause = WORD.findall(piece)
        for at, token in enumerate(clause):
            for n, part in enumerate(token.split("-")):
                if not part[:1].isupper() or is_shouted(part) or _allowed(part, words["allowed"]):
                    continue
                if at == 0 and n == 0 and not _first_is_name(clause, piece, words):
                    continue  # the first word of a sentence is capitalised anyway
                found.append(bare(part))
    return found


def _allowed(word: str, allowed: set[str]) -> bool:
    low = bare(word).lower()
    return low in allowed or singular(low) in allowed


def _first_is_name(clause: list[str], piece: str, words: dict) -> bool:
    """As game/dm/lint_names.py first_is_name: "Bob, the baker's boy", "Bob says", "Bob the kobold"."""
    low = bare(clause[0]).lower()
    if low in STARTERS | INVERSIONS | COMMON_STARTS or low.endswith("ly") or singular(low) in words["kinds"]:
        return False
    if APPOSITIVE.match(piece):
        return True
    if len(clause) < 2 or low in words["openers"]:
        return False
    after = clause[1].lower()
    if after in SPEAKING or after in ACTOR_VERBS:
        return True
    return after == "the" and len(clause) > 2 and singular(clause[2].lower()) in words["kinds"]
