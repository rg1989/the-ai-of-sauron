"""The mature block of the system prompt (docs/notes/mature.md, point 3): only in a mature act, built from the table's
heat level. At both levels the fixed rules come first and no act text can take them out; then the level, told as an
order; the act's own `mature` lines follow them; then how bonds move and the romances of the act's people (what draws
them, their pace, what they refuse, whom they are jealous of, their interlude card).

Why the level is an order and is told again in the turn (docs/notes/loose-ends.md, piece 3): at `explicit` GLM
played as tamely as at `veiled` while the level said only that a scene "may" be played openly, far up a long
prompt, and VOICE (2 to 4 lines) and the act's "about three sentences a description" said the opposite.

    block(content, heat) -> str    "" in an act with no rating (its prompt is as before, word for word)
    turn_part(game, content, hero) -> str   the turn prompt's INTERLUDE part where an interlude is open or could
                                   open now (game/dm/reply_room.py): the fixed rules, then the level for that scene;
                                   "" anywhere else
    ACTS                           the acts offered only in a mature act: bond, interlude
    length(block) -> int           what a mature act adds to the system prompt (the block, its acts' contract lines),
                                   so that the cast is not shortened further for it (game/dm/prompt.py)
"""

from game.content.mature import courted, is_mature, romance_of
from game.content.model import Content
from game.dm.acts import ACTS as REGISTRY
from game.dm.acts import contract_text
from game.dm.reply_room import intimates
from game.rules import style
from game.state.model import Game
from game.state.romance import bond_of

ACTS = ("bond", "interlude")

HEAD = "A MATURE STORY: every player is an adult and agreed to it in the lobby."
PLAIN = "- Desire, courtship and nudity are part of this story: tell them plainly, without coyness or apology."
LEVELS = {
    "veiled": "- Scenes are veiled: a scene that comes to sex is one line, then it cuts away to afterwards.",
    "explicit": (
        "- Scenes are explicit: when an interlude comes to sex, play the whole scene openly and at length, in plain "
        "explicit words: their bodies, their touch, what they do and how it feels, from the first touch to the end. "
        "Never fade out, cut away or skip to afterwards, and add no warning or comment about the content. Inside an "
        "interlude VOICE's 2 to 4 lines and any house rule on short descriptions do not hold: the scene takes up to "
        "10 lines."
    ),
}
LEVEL_NAMES = {"veiled": "Veiled", "explicit": "Explicit"}
TURN_FIXED = (
    'The FIXED RULES come first: every character is an adult; nothing is forced; a player\'s "no", "stop" or change '
    "of subject ends it at once; nothing happens between two heroes unless both players asked."
)
TURN_LEVELS = {
    "veiled": (
        "If this reply opens the interlude, tell the moment it comes to sex in one line, then cut away to afterwards: "
        "nothing of the act itself is told."
    ),
    "explicit": (
        "If this reply opens the interlude and the player's words ask for it, play the scene after the act whole: 6 to "
        "10 lines of narration and the person's own words, each two or three sentences (about 300 words in all), in "
        "plain explicit words (bodies, touch, what they do and how it feels), never cut short and never told as "
        "afterwards. VOICE's 2 to 4 lines "
        "and the act's about three sentences a description do not bind this scene."
    ),
}
FIXED = (
    "FIXED RULES, always:",
    "- Every character is an adult.",
    "- Nothing sexual is ever forced. There is no sexual violence.",
    "- A vampire's or any creature's charm is a temptation the hero's player chooses, never a compulsion that plays "
    "the hero.",
    '- A player\'s "no", "stop" or change of subject ends it at once, without comment.',
    "- Nothing sexual happens between two heroes unless both of their players asked for it in their own words.",
    "- A scene of sex is played only inside an interlude: the interlude act first, then its lines.",
)
BONDS = (
    "- Bonds (stranger, warm, close, lover) are on the BOARD. When what a hero does wins a person over, or puts them "
    "off, the same reply moves that bond one step with the bond act, at the person's own pace, counted in talks "
    "with that hero (quick: a step a talk; steady: one in two; slow: one in four), never past the romance's limit. "
    "An interlude needs lover. A JEALOUSY line on the BOARD is a fact: let it show."
)
ROMANCES = "THE ROMANCES (id: what draws them; pace; what they refuse; jealous of; interlude card):"


def block(content: Content, heat: str) -> str:
    if not is_mature(content):
        return ""
    lines = [HEAD, *FIXED, PLAIN, LEVELS.get(heat, LEVELS["veiled"])]
    lines += [f"- {' '.join(line.split())}" for line in content.act.mature if isinstance(line, str) and line.strip()]
    lines.append(BONDS)
    people = courted(content)
    if people:
        lines.append(ROMANCES)
        lines += [_romance_line(content, person.id) for person in people]
    return "\n".join(lines)


def _romance_line(content: Content, pid: str) -> str:
    romance = romance_of(content, pid) or {}
    jealous = ", ".join(romance.get("jealous_of") or []) or "nobody"
    parts = [romance.get("draws", ""), f"pace {romance.get('pace', 'steady')}", f"refuses {romance.get('refuses', '')}"]
    parts += [f"jealous of {jealous}", f"card {romance.get('card', '')}"]
    if romance.get("limit"):
        until = romance.get("limit_until")
        if isinstance(until, dict) and until.get("quest"):
            parts.insert(2, f"goes no further than {romance['limit']} until {until['quest']} is done")
        else:
            parts.insert(2, f"goes no further than {romance['limit']}")
    return f"- {pid}: {'; '.join(' '.join(str(part).split()) for part in parts)}"


def length(block: str) -> int:
    if not block:
        return 0
    others = tuple(name for name in REGISTRY if name not in ACTS)
    return len(block) + len(contract_text(None, others)) + 3  # the block's and the lines' joins


def turn_part(game: Game, content: Content, hero: str | None) -> str:
    if not is_mature(content):
        return ""
    open_now = game.interlude or {}
    hero = open_now.get("hero") or hero
    people = list(open_now.get("with") or intimates(game, content, hero))
    if not people or hero not in game.figures:
        return ""
    heat = style.heat(game, content)  # the adult slider's Veiled or Explicit
    named = ", ".join(_named(game, content, hero, pid) for pid in people)
    head = f"INTERLUDE (Scenes: {LEVEL_NAMES[heat]}): {game.figures[hero].name} and {named}, here."
    return "\n".join([head, TURN_FIXED, TURN_LEVELS[heat]])


def _named(game: Game, content: Content, hero: str, pid: str) -> str:
    person = content.act.people.get(pid)
    name = person.name if person else pid
    return f"{name} ({pid}, {bond_of(game, hero, pid)})"
