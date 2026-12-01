"""Lint rules about what the board shows of a figure (narrator lines; play-2 findings 2 and 6):

- a capture told of a creature still standing ("Nib collapses into a flutter of paper that flies home") is refused:
  the catch act comes first, then the line (a slay act's words say nothing bursts into pages: game/rules/defeat.py);
- a figure at full health told as hurt or nearly beaten ("Gorp looks wobbly already, one good whack from sleepy" at
  5 of 5) is refused: the players read the board's health from these words;
- a heal told when nobody it names was healed in this answer ("golden light stitches Roman back to his feet", play-3
  hand [210]; "the scratches on his hand close up", fix-3) is refused: the attack step with the heal comes first;
  with no hp_before (a lint outside an answer) only a figure still down is checked;
- the heroes told alone while a foe stands here ("leaving the heroes alone" with Gorp
  beside them, play-3 slice [150]) is refused;
- in a fight, a figure standing here told as down, knocked out or missing its turn ("Nina is down, knocked silly,
  and misses the turn" before any die was rolled; the dice then said Gorp missed: recordings/mine/after1 [135]) is
  refused (game/dm/lint_down.py). Outside a fight the aftermath may say the heroes were knocked silly (they are up
  again by then);
- in a slay act, a figure standing here told as dead, slain or laid to rest ("Nib falls dead" before the blow) is
  refused: the attack or catch step that ends it comes first (game/dm/lint_dead.py, the capture rule's twin).

The figure told is the one named nearest before the words in the same piece (a possessive name, "Nib's pie wobbles",
tells of a thing, not the figure).

    shown_problems(piece, scene, hp_before=None, fighting=False) -> [problem]
"""

import re

from game.dm.lint_dead import dead_problems
from game.dm.lint_down import down_problems
from game.dm.scene import Scene
from game.dm.words import WORD, bare, is_possessive
from game.rules import defeat

CAPTURE = re.compile(
    r"\b(?:burst|bursts|bursting|collapses?|collapsing|dissolves?|dissolving|explodes?|exploding|crumples?)\s+into\s+"
    r"(?:an?\s+)?(?:\w+\s+){0,2}?(?:of\s+)?(?:paper|pages?)\b"
    r"|\b(?:flies|fly|flying|flutters?|fluttering|whisks?|sails?|swirls?)\s+(?:back\s+)?home\b"
    r"|\bre-?shelved\b",
    re.I,
)
HURT = re.compile(
    r"\b(?:wobbly|battered|bruised|wounded|injured|bleeding|reeling|woozy|groggy|dazed|limping|barely\s+standing"
    r"|last\s+legs|nearly\s+(?:beaten|done\s+for|down|out)"
    r"|one\s+(?:good\s+|more\s+|solid\s+)?(?:whack|knock|hit|bonk|thump|blow|swat|smack)\s+(?:from|away))\b",
    re.I,
)
HEALED = re.compile(
    r"\b(?:heals|healed|healing\s+(?:light|glow|warmth)|wounds?\s+(?:close|closes|knit|knits|mend|mends)"
    r"|patched\s+up|good\s+as\s+new"
    r"|(?:scratch|scratches|cut|cuts|bruise|bruises|scrape|scrapes)\s+(?:\w+\s+){0,4}?(?:close[sd]?|fade[sd]?|"
    r"vanish(?:es|ed)?|heal(?:s|ed)?|mend(?:s|ed)?|knit(?:s|ted)?)(?:\s+up)?)\b",
    re.I,
)
RISEN = re.compile(
    r"\b(?:back\s+(?:on|to)\s+(?:his|her|their|its)\s+feet|(?:stands?|springs?|leaps?|gets?|climbs?|hops?)\s+up"
    r"|revived?|revives|wakes?\s+up|comes?\s+round)\b",
    re.I,
)
ALONE = re.compile(
    r"\b(?:leav\w*\s+(?:the\s+heroes|them|the\s+party|you|the\s+(?:two|three)\s+of\s+(?:you|them))\s+(?:alone|in\s+the)\b"
    r"|(?:heroes|party|they|you)\s+(?:are|stand)\s+(?:alone|on\s+(?:their|your)\s+own)"
    r"|alone\s+at\s+last|the\s+coast\s+is\s+clear)",
    re.I,
)

PRONOUNS = frozenset("he she they it we you i".split())


def shown_problems(piece: str, scene: Scene, hp_before: dict | None = None, fighting: bool = False) -> list[str]:
    """`fighting`: a fight is on (game.fight), where a standing figure is never told as down."""
    problems = down_problems(piece, scene, hp_before) if fighting else []
    if scene.defeat == "slay":
        problems += dead_problems(piece, scene)
    for found in CAPTURE.finditer(piece):
        fig = _told(piece, found.start(), scene)
        if fig is not None and fig.side not in ("hero", "friend"):
            problems.append(defeat.words(scene.defeat)["capture"].format(name=fig.name))
    for found in HURT.finditer(piece):
        fig = _told(piece, found.start(), scene)
        if fig is not None and fig.hp >= fig.max_hp and not fig.down:
            problems.append(f"{fig.name} is unhurt: never tell them as hurt or nearly beaten.")
    foes = [f for f in scene.here if f.side == "foe" and f.status == "here"]
    if foes and ALONE.search(piece):
        problems.append(f"{foes[0].name} still stands here: never tell the heroes alone.")
    if HEALED.search(piece):
        problems += _unhealed(piece, scene, hp_before)
    if RISEN.search(piece):
        problems += _unhealed(piece, scene, hp_before, rising=True)
    return problems


def _unhealed(piece: str, scene: Scene, hp_before: dict | None, rising: bool = False) -> list[str]:
    """A heal told when nobody it names was healed in this answer (with hp_before), else of a figure still down.
    For rising-from-down words (`rising=True`), only figures currently down or starting at <= 0 HP are checked."""
    named = _named(piece, scene)
    if rising:
        named = [fig for fig in named if fig.down or (hp_before is not None and hp_before.get(fig.id, 1) <= 0)]
    if hp_before is None:
        return [
            f"{fig.name} is down at 0 HP: tell them healed or up only after the attack step that heals them."
            for fig in named
            if fig.down
        ]
    if not named or any(fig.hp > hp_before.get(fig.id, fig.hp) for fig in named):
        return []
    who = named[-1]
    return [f"{who.name} was not healed: tell a heal only after the attack step that heals them, or leave it out."]


def _named(piece: str, scene: Scene) -> list:
    """The figures standing here that the piece names, in order (a possessive counts: "Roman's wounds close")."""
    found = {}
    for word in WORD.findall(piece):
        fig = scene.figure_named(bare(word))
        if fig is not None:
            found[fig.id] = fig
    return list(found.values())


def _told(piece: str, end: int, scene: Scene):
    """The figure standing here named nearest before `end` in the piece; None when a possessive or a pronoun is
    nearer ("Nina, they are small, wobbly": they are the kobolds)."""
    before = WORD.findall(piece[:end])
    after = WORD.findall(piece[end:])
    nxt = after[0] if after else ""
    for word in reversed(before):
        if word.lower() in PRONOUNS:
            return None
        fig = scene.figure_named(bare(word))
        if fig is not None:
            return None if is_possessive(word, nxt) else fig
        nxt = word
    return None
