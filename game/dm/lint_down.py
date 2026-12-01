"""The down rule (game/dm/lint_shown.py calls it, in a fight only): a figure standing here (above 0 HP, not down)
told as down, knocked out or missing its turn is refused (recordings/mine/after1 [135]: "Nina is down, knocked
silly, and misses the turn" before any die was rolled; the dice then said Gorp missed).

The figure told is the one named as the subject ("Nina, Roman and Folio are down", "Nina crumples"), the one
knocked ("Gorp knocks poor Nina silly", "Gorp knocks out Nina"), else the one named nearest before the words. A
pronoun told down ("She is down", "knocks her out cold") is refused when nobody here is down: it can mean nobody
else. A figure at 0 HP when this answer began may be told in the past ("who was out cold a moment ago").

    down_problems(piece, scene, hp_before=None) -> [problem]
"""

import re

from game.dm.scene import Scene
from game.dm.words import WORD, bare, is_possessive

# "goes down the well", "is down the lane", "down into the mine", "down to his last pie": a way, not a fall.
AWAY = (
    r"(?!\s+(?:the|a|an|into|onto|his|her|its|their|this|that|below|toward|towards|through|past|along)\b)"
    r"(?!\s+to\s+(?!the\s+(?:ground|floor)\b))"
)
# After goes/go/went only: a hero climbing down ("goes down first", "goes down after Gorp").
MOVING = r"(?!\s+(?:first|again|after|next|ahead|low|quickly|slowly|carefully|together|too)\b)"
# A figure that drops flat on purpose or falls about laughing is not down.
UP = (
    r"(?!,?\s+(?:to\s+dodge|just\s+in\s+time|laughing|giggling|cackling|in\s+(?:a\s+sulk|giggles|laughter)"
    r"|with\s+laughter|and\s+(?:rolls|grovels|laughs|giggles|sulks))\b)"
)
KNEES = r"(?!\s+to\s+(?:her|his|their|its|one)\s+knees?\b)"  # "crumples to her knees": hurt, still up
GROUND = r"(?:ground|floor|rails|cobbles|stones|dirt|mud|grass)"
NAMES = r"[A-Z]\w*(?:(?:,\s*|,?\s+and\s+)[A-Z]\w*)*"
SUBJECT = rf"\b(?P<names>{NAMES}|(?i:she|he|they)\b)(?:\s+(?:both|all))?"
# The figures named right before the verb went down ("Nina is down", "She's down!", "Roman and Nina both go down").
DOWN_SUBJECT = re.compile(
    rf"{SUBJECT}(?:"
    rf"(?:\s+(?:is|are)(?:\s+(?:both|all))?|'s|'re)\s+(?:down\b{AWAY}|out(?=\s*(?:[!.,;]|$))|out\s+of\s+the\s+fight\b)"
    rf"|\s+(?:goes|go|went)(?:\s+(?:both|all))?\s+down\b{AWAY}{MOVING}"
    rf"|\s+(?i:crumples?|crumpled|collapses?|collapsed|keels?\s+over|keeled\s+over)\b(?!\s+into\b){KNEES}"
    rf"(?i:\s+(?:down\s+)?(?:to|onto|on)\s+the\s+{GROUND}\b)?+{UP}"
    rf"|\s+(?i:is|are|lies|lie|lay|slumps?|slumped),?\s+(?:unconscious|senseless)\b"
    r")"
)
# Words that tell a figure down wherever it is named. `who`: the words between the verb and the down word ("knocks
# poor Nina silly"); `after`: the word right after ("knocks out Nina", "Down goes Nina").
DOWN = re.compile(
    r"\b(?P<verb>knock(?:s|ed|ing)?|lays?|laid|puts?)\s+(?P<who>(?:\w+\s+){0,2}?)(?P<word>silly|out(?!\s+of\b)|flat"
    r"|cold|senseless|unconscious|down|on\s+the\s+(?:ground|floor)|off\s+(?:her|his|their|its)\s+feet)\b"
    r"(?:\s+(?P<after>[\w']+))?"
    r"|\bout\s+cold\b|\bdown\s+for\s+the\s+count\b"
    r"|\b(?:miss(?:es|ed)?|loses?|lost|skips?|skipped|forfeits?)\s+(?:the|her|his|their|its|a)\s+(?:next\s+)?turn\b"
    r"|\b(?:can'?t|cannot)\s+act\s+(?:this|next)\s+(?:turn|round)\b"
    rf"|\b(?:falls?|fell)\s+down\b{AWAY}"
    r"|\b(?:falls?|fell|sinks?|sank|tumbles?|tumbled|crumples?|crumpled|collapses?|collapsed)\s+(?:down\s+)?"
    rf"(?:to|onto|on)\s+the\s+{GROUND}\b{UP}"
    r"|\bdown\s+goes\s+(?P<goes>\w+)",
    re.I,
)
PAST = re.compile(r"\b(?:ago|was|were|had\s+been)\b", re.I)

PRONOUNS = frozenset("he she they it we you i".split())
SUBJECTS = frozenset("he she they".split())
OBJECTS = frozenset("him her them".split())
THINGS_AHEAD = frozenset("the a an his her its their some one".split())  # "knocks down the pie": a thing
LINKS = frozenset("is are was were goes go went just simply then now quite".split())  # "she is out cold"
ADVERBS = frozenset("right clean clear straight".split())  # "knocks Nina clean out"
SOMEONE = "a pronoun"  # a pronoun told down: nobody the piece names


def down_problems(piece: str, scene: Scene, hp_before: dict | None = None) -> list[str]:
    told = _subjects(piece, scene) + [_knocked(found, piece, scene) for found in DOWN.finditer(piece)]
    past = hp_before is not None and PAST.search(piece) is not None
    was_down = {fid for fid, hp in (hp_before or {}).items() if hp <= 0} if past else set()
    standing = {
        fig.id: fig
        for fig in told
        if fig is not None and fig is not SOMEONE and fig.hp > 0 and not fig.down and fig.id not in was_down
    }
    problems = [
        f"{fig.name} is not down: tell a blow and what it did only from the dice the game rolled."
        for fig in standing.values()
    ]
    if any(fig is SOMEONE for fig in told) and not was_down and not any(fig.down for fig in scene.here):
        problems.append("Nobody here is down: tell a blow and what it did only from the dice the game rolled.")
    return problems


def _subjects(piece: str, scene: Scene) -> list:
    told: list = []
    for found in DOWN_SUBJECT.finditer(piece):
        names = found["names"]
        if names.lower() in SUBJECTS:
            told.append(SOMEONE)
            continue
        named = re.findall(r"[A-Z]\w*", names)
        if " and " not in names:
            named = named[-1:]  # "Roman, Nina is down": Roman is spoken to
        told += [scene.figure_named(name) for name in named]
    return told


def _knocked(found: re.Match, piece: str, scene: Scene):
    """The figure a DOWN match tells of (a figure, SOMEONE or None)."""
    if found["goes"]:
        return scene.figure_named(found["goes"])
    if found["verb"] and found["word"].lower() == "down" and not found["verb"].lower().startswith("knock"):
        return None  # "puts the pie down"
    words = [w for w in (found["who"] or "").split() if w.lower() not in ADVERBS]
    if words:
        last = words[-1]
        if last.lower() in OBJECTS:
            return SOMEONE
        return scene.figure_named(last)  # "knocks the pie down": a thing, nobody
    after = found["after"]
    if after and (is_possessive(after) or after.lower() in THINGS_AHEAD):
        return None  # "knocks down Nina's pie", "knocks down the pie"
    if after and scene.figure_named(after) is not None:
        return scene.figure_named(after)
    return _nearest(piece, found.start(), scene)


def _nearest(piece: str, end: int, scene: Scene):
    """The figure named nearest before `end`; SOMEONE for a subject pronoun right before ("she is out cold"); None
    when a possessive or another pronoun is nearer."""
    close = True
    before = WORD.findall(piece[:end])
    after = WORD.findall(piece[end:])
    nxt = after[0] if after else ""
    for word in reversed(before):
        low = word.lower()
        if low in PRONOUNS:
            return SOMEONE if close and low in SUBJECTS else None
        fig = scene.figure_named(bare(word))
        if fig is not None:
            return None if is_possessive(word, nxt) else fig
        close = close and low in LINKS
        nxt = word
    return None
