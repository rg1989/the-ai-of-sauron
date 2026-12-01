"""The turn prompt's PEOPLE HERE part (lesson 51): what the people near the heroes are, know and keep secret.

The system prompt carries each person in one shortened line (game/dm/prompt.py), and nothing else read a person's
`knows` or `secrets`: in the final play of The Invitation the DM made up and contradicted facts written there. An
act that says `"brief": "near"` gets this part in every turn prompt: for each person or named creature of the act
who stands within NEAR squares of a hero and in the party's sight (game/rules/sight.py), nearest first and at most
MOST of them, the name, the whole persona, what they can hand out (game/rules/stock.py), what they KNOW and their
SECRETS under the rule of a secret. The part has its own length limit, LIMIT, and does not count against the system
prompt's: a long list loses its farthest person whole, never half a sentence; the nearest always stays.

    part(game, content) -> str     "" in an act without brief, or with nobody of the act near
    parts(game, content) -> [str]  the part as the turn prompt's list of parts: [] where it is ""

Why LIMIT is 7500: measured on The Invitation (2026-11-19), the ten people of Karnholt come to 830 to 1,950
characters each in this part (the persona, what they hand out, knows and secrets; the median 1,480), and the four
largest of them to 6,830 with the head lines about 7,100. 7,500 keeps any four of them whole, and stops a made-up
crowd of long entries from swamping the turn.
"""

import re

from game.content.model import Content, Person
from game.rules import sight, stock
from game.rules.grid import distance
from game.state.model import Figure, Game

NEAR = 8  # squares from a hero
MOST = 4  # people a turn
LIMIT = 7500  # characters of the whole part
RECENT_SPEAKERS = 6  # log lines scanned for NPCs currently in conversation
_WORDS = re.compile(r"[a-z]+")
HEAD = "PEOPLE HERE (the people of the story near the heroes, nearest first)"
TRUTH = (
    "What is written here is the truth of this story. Never contradict it and never add to it: no new family, past, "
    "name or fact."
)
KNOWS = "KNOWS (say it when it fits):"
SECRET = (
    "SECRETS (a secret is kept; it comes out only by the person's own way, a won check, or the proof in a hero's "
    "hands, and then exactly as written, never changed and never added to):"
)
VOICES = {"none": "has no words: never give a say; the narrator tells its sounds", "few": "speaks at most four words"}


def part(game: Game, content: Content, said: tuple[str, str] | None = None) -> str:
    if getattr(content.act, "brief", "") != "near":
        return ""
    near = _near(game, content, said)
    blocks = [_block(game, content, person, far) for person, far in near]
    while len(blocks) > 1 and len(_joined(blocks)) > LIMIT:
        blocks.pop()  # the farthest first
    return _joined(blocks) if blocks else ""


def parts(game: Game, content: Content, said: tuple[str, str] | None = None) -> list[str]:
    text = part(game, content, said)
    return [text] if text else []


def _joined(blocks: list[str]) -> str:
    return "\n".join([HEAD, TRUTH, *blocks])


def _mentioned(person: Person, words: set[str]) -> bool:
    if not words:
        return False
    if person.id.lower() in words:
        return True
    return any(len(w) >= 3 and w in words for w in _WORDS.findall(person.name.lower()))


def _near(game: Game, content: Content, said: tuple[str, str] | None = None) -> list[tuple[Person, int]]:
    shown = sight.in_sight(game, content)
    heroes = [f for f in game.here() if f.side == "hero"]
    said_words = set(_WORDS.findall(said[1].lower())) if said and said[1] else set()
    recent = {line.by for line in game.log[-RECENT_SPEAKERS:] if line.by != "narrator"}
    found = []
    for order, person in enumerate(content.act.people.values()):
        fig = game.figures.get(person.id)
        far = _nearest(fig, heroes) if fig is not None and fig.id in shown else None
        if far is None:
            continue
        named = _mentioned(person, said_words)
        if far <= NEAR or named:
            # Priority 0: explicitly addressed in `said`, 1: spoke recently & near, 2: everyone else near
            rank = 0 if named else (1 if person.id in recent else 2)
            found.append((rank, far, order, person))
    found.sort(key=lambda entry: (entry[0], entry[1], entry[2]))
    return [(person, far) for _, far, _, person in found[:MOST]]


def _nearest(fig: Figure, heroes: list[Figure]) -> int | None:
    if fig.side == "hero" or fig.status != "here" or not heroes:
        return None
    return min(distance(fig.cell, hero.cell) for hero in heroes)


def _block(game: Game, content: Content, person: Person, far: int) -> str:
    squares = "square" if far == 1 else "squares"
    persona = _plain(person.persona)
    who = persona if persona.startswith(person.name) else f"{person.name}. {persona}".strip()
    voice = VOICES.get(getattr(person, "voice_of", ""))
    lines = [f"- {person.id} ({far} {squares} from the nearest hero): {who}"]
    if voice:
        lines.append(f"  {person.name} {voice}.")
    handed = stock.offered(game, content, person)
    if handed:
        lines.append(f"  Can hand out (give): {handed}.")
    if person.knows:
        lines.append(f"  {KNOWS} " + " ".join(_plain(fact) for fact in person.knows))
    if person.secrets:
        lines.append(f"  {SECRET} " + " ".join(_plain(fact) for fact in person.secrets))
    return "\n".join(lines)


def _plain(text: str) -> str:
    return " ".join(str(text).split())
