"""Did the player say their hero strikes? Ported from the old game's declares_attack
(archive/old-project/code/dm/game/dm_reply.py): a blow, a shot or a cast at someone, in a sentence
that does not ask. A shout ("Oi! Drop those pies!"), a question that only holds an attack word ("can I hit her
from here?"), "hit points" and the idioms of "charge" are talk: the DM answers them as talk (game/dm/acts/attack.py
refuses an attack the player did not declare).

A peaceful line is talk too (churchyard play1: "I step aside from the door and lower my dagger. Go, then" was read
as a blow): a verb of attack after a negation or a refusal in its own clause ("I will not strike", "rather than
attack") counts for nothing, and so does an idiom ("strike a bargain"). A weapon is a thing in a hand: its name
declares a blow only when it is aimed with a preposition ("dagger into her heart") in a clause that does not lower,
sheathe, drop, hold or point it.

    declares_attack(said, names=(), weapons=()) -> bool    names: the hero's own spells and features ("magic
                                               missile"): naming one in a sentence that does not ask declares it
    spoken_names(attacks) -> (names, weapons)  a figure's attacks parted as the callers pass them
"""

import re

# "charge" is a blow, but not "in charge", "take charge", "no charge", "free of charge" or a price.
CHARGE = (
    r"(?<!in )(?<!no )(?<!of )(?<!take )(?<!took )charges?"
    r"(?!\s+(?:you|them|him|her|us|nothing|a fee|a price|\d+|one|two|three|four|five|ten)\b)"
)
ATTACK_WORDS = re.compile(
    r"\b(attacks?|stabs?|strikes?|swings?|slash(?:es)?|(?<!a )(?<!the )(?<!one )(?<!another )slic(?:e|es)\b(?!\s+of\b)"
    r"|kills?|(?<!a )(?<!the )chops?|knock(?:s|ing)?\s+(?:out\b|(?:\w+\s+){1,3}?out\b)"
    r"|shoots?|fires? at|hits?|punch(?:es)?|kicks?|cleaves?|"
    r"lunges?|thrusts?|smash(?:es)?|bash(?:es)?|whacks?|thwacks?|bonks?|clubs?|"
    r"behead|skewer|shank|loose an arrow|casts? [\w ]{1,24}? (?:at|on)|throws? [\w ]{1,24}? at|"
    r"hurls? [\w ]{1,24}? at|flings? [\w ]{1,24}? at|dash(?:es)? (?:the|my|a|his|her) [\w ]{1,24}? (?:at|in|into|over)|"
    r"uses? [\w ]{1,24}? (?:at|on)|heals?|"
    r"drive (?:my|the|a) \w+ into|bring (?:my|the) \w+ down on|slit|gut|impale|" + CHARGE + r"|"
    r"rush(?:es)? at|tackles?|leaps? at|jumps? at)\b",
    re.I,
)
UTILITY_ITEMS = (
    r"(?:keys?|ropes?|lockpicks?|thieves'? tools|lanterns?|torches?|candles?|oil|chalk|crowbars?|mirrors?|"
    r"bells?|quills?|pens?|ink|maps?|compass(?:es)?|shovels?|spades?|brooms?|buckets?|cups?|mugs?|plates?|"
    r"cloths?|rags?|bandages?|salves?|herbs?|tinderbox(?:es)?)"
)
INANIMATE = (
    r"(?:doors?|gates?|locks?|chests?|crates?|barrels?|wells?|ropes?|traps?|levers?|latches?|bolts?|windows?|"
    r"shutters?|hearths?|fires?|candles?|lamps?|lanterns?|tables?|chairs?|altars?|bells?|pedestals?|mirrors?|"
    r"walls?|floors?|ground|dirt|pebbles?|stones?|rocks?|planks?|boards?|bridges?|carts?|stalls?|signs?|books?|"
    r"journals?|diaries|pages?|maps?)"
)
NOT_A_BLOW = re.compile(
    r"\bhit[ -]?(?:points?|dic?e)\b"
    r"|\bstrik(?:e|es|ing) (?:a|the|up a) (?:bargain|deal|match|pose|chord|note|light)\b"
    r"|\bstrikes? me as\b|\bhits? (?:the road|it off|home)\b|\bkill(?:s|ing)?\s+time\b"
    rf"|\bkick(?:s|ed|ing)?\s+(?:open\s+)?(?:the|a|an|this|that)\s+{INANIMATE}\b"
    rf"|\buses?\s+(?:the|my|a|an|this|that|his|her)\s+{UTILITY_ITEMS}\s+(?:at|on)\b"
    rf"|\buses?\s+[\w ']{{1,24}}?\s+(?:at|on)\s+(?:the|a|an|this|that)\s+{INANIMATE}\b",
    re.I,
)
# A sentence that asks: it opens with a question word, or a question follows a comma ("before I shoot, what...").
ASKS = re.compile(
    r"^\W*(?:what|how|who|where|why|which|can|could|do|does|did|is|are|am|will|would|should|may)\b"
    r"|,\s*(?:what|how|which|can|could|do|does|should)\b",
    re.I,
)
SENTENCE = re.compile(r"[^.!?]+[.!?]*")
# A clause ends at a comma, a colon or a joining word: "I don't wait: I stab him" strikes.
CLAUSE = re.compile(r"[,;:]|\b(?:and|but|then|so)\b", re.I)
# Urgency/resolve phrases that hold a negation word but do not take back the blow ("I do not hesitate to stab").
RESOLVE = re.compile(
    r"\b(?:(?:do|does|did|will|would)\s+not|(?:don|doesn|didn|won|wouldn)['’]t|never)\s+hesitat(?:e|es|ed|ing)\b"
    r"|\b(?:without|no)\s+(?:hesitation|mercy|warning|waiting|stopping|a\s+second\s+thought)\b",
    re.I,
)
NEGATION = re.compile(
    r"n['’]t\b|\b(?:not|never|no|refuses? to|refused to|stops?|stopped|ceases?|rather than|instead of|without|"
    r"holds? off)\b",
    re.I,
)
# What a hand does with a weapon that is no blow.
STILL = re.compile(
    r"\b(?:lower(?:s|ed|ing)?|sheath(?:e|es|ed|ing)?|holsters?|stows?|drops?|dropped|puts?\b.{0,24}\b(?:away|down)|"
    r"sets?\b.{0,24}\bdown|lays?\b.{0,24}\bdown|points?|aims?|holds?|raises?|keeps?|levels?|brandish(?:es)?|"
    r"shows?|offers?|hands?|gives?|in hand)\b",
    re.I,
)
AIMED = r"\s+(?:\w+\s+){0,2}?(?:at|into|against|through)\b"
WEAPON_KINDS = ("melee", "ranged")


def declares_attack(said: str | None, names=(), weapons=()) -> bool:
    """True when the player says their hero attacks (or names one of its attacks), in a sentence that does not ask."""
    own = [re.compile(rf"\b{re.escape(name)}\b", re.I) for name in names if name]
    aimed = [re.compile(rf"\b{re.escape(name)}\b{AIMED}", re.I) for name in weapons if name]
    for sentence in SENTENCE.findall(NOT_A_BLOW.sub("", said or "")):
        asks = sentence.rstrip().endswith("?") or ASKS.search(sentence)
        if asks:
            continue
        if _strikes(sentence) or _names_one(sentence, own) or _aims_one(sentence, aimed):
            return True
    return False


def spoken_names(attacks) -> tuple[list[str], list[str]]:
    """A figure's attacks parted: spells and features (their name declares them) and weapons (a thing in a hand)."""
    names = [a.name for a in attacks if a.kind not in WEAPON_KINDS]
    weapons = [a.name for a in attacks if a.kind in WEAPON_KINDS]
    return names, weapons


def _strikes(sentence: str) -> bool:
    """A verb of attack that no negation in its own clause takes back."""
    return any(not _negated(sentence[: hit.start()]) for hit in ATTACK_WORDS.finditer(sentence))


def _names_one(sentence: str, own) -> bool:
    return any(not _negated(sentence[: hit.start()]) for name in own for hit in name.finditer(sentence))


def _aims_one(sentence: str, aimed) -> bool:
    """A weapon aimed with a preposition ("dagger into her heart"), in a clause that does not still or point it."""
    for name in aimed:
        for hit in name.finditer(sentence):
            clause = _clause(sentence[: hit.start()])
            if not _negated(sentence[: hit.start()]) and not STILL.search(clause + " " + hit.group(0)):
                return True
    return False


def _negated(before: str) -> bool:
    return bool(NEGATION.search(RESOLVE.sub("", _clause(before))))


def _clause(before: str) -> str:
    """The words of the clause that leads up to a point in a sentence."""
    return CLAUSE.split(before)[-1]
