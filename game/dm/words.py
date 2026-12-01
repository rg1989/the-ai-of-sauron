"""The narration lint's fixed word lists and small word helpers (game/dm/lint.py). Pure data, no game state."""

import re

# Common things a figure can hold or wear, singular. With the catalogue's item words and kind names they make the
# vocabulary of visible things a line may not hand to a figure that does not have them. Words that are too often
# something else in a sentence ("bow", "ink", "sign", "chest") are left out on purpose.
THINGS = frozenset(
    """
    sunglasses glasses spectacles goggles monocle eyepatch hat cap crown helmet helm hood bonnet tiara wig mask beret
    turban circlet headband earring cloak cape scarf apron robe coat jacket vest shawl boot shoe slipper glove gauntlet
    belt necklace amulet pendant ring bracelet medal badge bowtie sash armor armour breastplate backpack satchel pouch
    purse sword dagger knife axe hammer mace spear staff quarterstaff club cudgel longbow shortbow crossbow arrow sling
    whip wand rapier scimitar trident pitchfork sickle scythe shield buckler javelin dart lance halberd flail fork spoon
    ladle spatula whisk tin pan pot kettle cup mug teacup teapot plate bowl jar jug bottle flask goblet tankard basket
    sack bag bucket barrel crate box pie tart cake cupcake muffin bun loaf bread cheese apple pear carrot turnip sausage
    cookie biscuit pastry sandwich egg lantern torch candle lamp rope net ladder shovel spade pickaxe broom mop rake hoe
    saw chisel key padlock chain hook bell whistle horn drum flute lute harp fiddle trumpet clipboard quill pen pencil
    inkpot scroll map letter notebook ledger banner flag placard coin gem jewel umbrella parasol fan mirror telescope
    compass hourglass cane crook flower bouquet rose daisy feather balloon doll ball kite handkerchief hankie pipe
    brush comb needle scissors potion vial orb crystal beard moustache mustache
    """.split()
)
MULTI_THINGS = (("rolling", "pin"), ("frying", "pan"), ("walking", "stick"), ("top", "hat"), ("magnifying", "glass"))

IRREGULAR = {
    "glasses": "glasses",
    "sunglasses": "sunglasses",
    "spectacles": "spectacles",
    "goggles": "goggles",
    "scissors": "scissors",
    "knives": "knife",
    "loaves": "loaf",
    "staves": "staff",
    "cookies": "cookie",
    "tomatoes": "tomato",
    "potatoes": "potato",
    "boxes": "box",
}

# Verbs and phrases that put a thing in a figure's hands or on its body. Window: how many words after may name it.
HOLD_VERBS = frozenset(
    """
    holding holds carrying carries clutching clutches wearing wears waving waves brandishing brandishes gripping grips
    juggling juggles balancing balances swinging swings hugging hugs cradling cradles clasping clasps wielding wields
    twirling twirls flourishing flourishes raising raises lifting lifts sporting sports donning dons draws drawing
    produces producing unsheathes unsheathing
    """.split()
)
# Verbs that take a thing from somewhere: fine when someone here holds it or it lies here (the give or pick_up
# moves it); refused when it exists nowhere on the board.
ACQUIRE_VERBS = frozenset("grabs grabbing snatches snatching seizes seizing takes taking".split())
# Two-word verbs: "pulls out a sword" brings out the figure's own thing, "picks up a key" takes one.
PHRASAL_OWN = frozenset("pulls pulling whips whipping takes taking fishes fishing puts putting slips slipping".split())
PHRASAL_OWN_PARTS = frozenset("out on".split())
PHRASAL_TAKE = frozenset("picks picking scoops scooping".split())
PHRASAL_TAKE_PARTS = frozenset("up".split())
# "in a paper crown": only a wearable thing is worn after "in" (a figure "hides in a barrel").
IN_WORDS = frozenset("a an his her its their".split())
WEARABLES = frozenset(
    """
    sunglasses glasses spectacles goggles monocle eyepatch hat cap crown helmet helm hood bonnet tiara wig mask beret
    turban circlet headband cloak cape scarf apron robe coat jacket vest shawl boot shoe slipper glove gauntlet belt
    necklace amulet pendant sash armor armour breastplate waistcoat
    """.split()
)
# A thing named with these right before it is the one standing there (scenery): "Gorp hugs the crate".
DEFINITE = frozenset("the this that".split())
HOLD_WINDOW = 6
# The window ends where the words aim ("swings at the pie") or compare ("a pie like a shield"), not hold.
WINDOW_STOPS = frozenset("at toward towards after past like as".split())
# Words that may stand between an owner and its thing ("Nib's shiny sunglasses", "his two pies").
ADJECTIVE_ENDS = ("ed", "y", "en", "le", "ish")
ADJECTIVES = frozenset(
    """
    two three both big old new red blue green gold golden best favourite own last huge tiny small tall long short
    shiny paper straw wooden silver pink purple yellow black white grey gray brown orange bright pair
    """.split()
)
OWNED_ADJECTIVES = 2  # at most this many words between an owner and its thing ("Nib's little red hat")
HAS = frozenset("has have".split())  # "Nib has two pies": a thing within WITH_WINDOW words
ON_WORDS = frozenset("on onto atop behind into off from".split())  # "on his crate": sitting on, not holding
WITH_WINDOW = 3
POSSESSIVE = frozenset("his her its their each both".split())
BODY = frozenset("hand hands arm arms claw claws paw paws grip head nose ear ears back hip shoulder".split())


# A thing said to lie around here.
REST_VERBS = frozenset(
    "lies lie lying sits sit sitting rests rest resting stands stand standing lay waits wait waiting perch perches "
    "perched sprawl sprawls".split()
)
REST_WINDOW = 3
GROUND_PHRASES = (("on", "the", "ground"), ("on", "the", "floor"), ("on", "the", "cobbles"), ("in", "the", "grass"))

# "Nib beside Roman", "Gorp at Nina's side": said to stand close.
NEAR_WORDS = frozenset("beside alongside".split())
SIDE_WORDS = frozenset("side elbow heels feet shoulder".split())
NEAR_SQUARES = 8


WORD = re.compile(r"[A-Za-z][A-Za-z'’]*(?:-[A-Za-z][A-Za-z'’]*)*")  # hyphenated words stay whole
# Where a new sentence (or quoted speech) starts, so its first word may be capitalised.
BREAKS = re.compile(r"<[^>]*>|[.!?;:\"“”—–()\n]|\.\.\.|…|(?<![A-Za-z])['‘’]")
# A sentence that starts "Word, a ..." or "Word, the ...": the word is someone being introduced ("Bob, the baker's
# boy, ..."), so it is judged as a name.
APPOSITIVE = re.compile(r"^\W*([A-Z][A-Za-z'’-]*)\s*,\s*(?:a|an|the|my|our|his|her|its|their|old|young|little)\b")

# -ing nouns that can be owned ("Roman's ring"), not present participles ("Maple's arriving").
ING_NOUNS = frozenset(
    """
    ring wing king thing string sling spring bunting pudding stocking ceiling building clothing wedding blessing
    feeling meaning warning offering shilling darling morning evening landing railing dwelling nothing something
    everything anything
    """.split()
)
# Words after "X's" that mark a contraction ("Roman's out cold", "Roman's battered"), not a possessive ("Nib's pie").
CONTRACTION_NEXT = frozenset(
    """
    not never no just still already almost nearly barely hardly quite very too so really even only right clean clear
    straight out down up off back away here there in on at by to from into onto over under near beside around about
    through past across inside outside been got gotten had done gone beaten knocked hurt wounded bruised battered
    injured dazed stunned groggy woozy wobbly dizzy weak tired dead slain asleep awake unconscious senseless flat cold
    fine okay ok well safe unhurt alive ready able sure certain alone one
    """.split()
)


def singular(word: str) -> str:
    """A noun's singular form, by plain rules: pies -> pie, berries -> berry, knives -> knife."""
    w = word.lower()
    if w in IRREGULAR:
        return IRREGULAR[w]
    if w.endswith("ies") and len(w) > 4:
        return w[:-3] + "y"
    if w.endswith(("ches", "shes", "sses", "xes")):
        return w[:-2]
    if w.endswith("s") and not w.endswith("ss") and len(w) > 3:
        return w[:-1]
    return w


def bare(word: str) -> str:
    """The word without a possessive: Maple's -> Maple."""
    for tail in ("'s", "’s", "'", "’"):
        if word.endswith(tail):
            return word[: -len(tail)]
    return word


def is_possessive(word: str, nxt: str = "") -> bool:
    """True for a possessive ("Nib's pie"); False for an "X's" contraction ("Roman's out cold", "Maple's arriving")."""
    if bare(word) == word:
        return False
    if nxt and word.lower().endswith(("'s", "’s")):
        low = bare(nxt).lower()
        if low in CONTRACTION_NEXT or (low.endswith("ing") and low not in ING_NOUNS):
            return False
    return True


def words_of(text: str) -> set[str]:
    """Every word of a text, lower-case and singular: what a figure's holds, wears or looks can show."""
    return {singular(bare(w)) for w in WORD.findall(text.replace("-", " ").replace("_", " "))}


def pieces(text: str) -> list[str]:
    """The text cut at sentence ends, sound tags, quotes and dashes (each piece keeps its commas)."""
    return [piece for piece in BREAKS.split(text) if WORD.search(piece)]


def comma_chunks(piece: str) -> list[list[str]]:
    """A piece cut at its commas, each chunk as its words."""
    return [words for words in (WORD.findall(chunk) for chunk in piece.split(",")) if words]


def clauses(text: str) -> list[list[str]]:
    """The text cut at sentence ends, sound tags, quotes and dashes, each piece as its words in order."""
    pieces = [WORD.findall(piece) for piece in BREAKS.split(text)]
    return [words for words in pieces if words]


def is_shouted(word: str) -> bool:
    return len(word) > 1 and word.isupper()


# A thing after one of these in the clause is being let go, so the figure need not hold it any more.
LETTING_GO = frozenset("drops dropped loses lost throws threw tosses tossed hands gives flings hurls lets".split())
