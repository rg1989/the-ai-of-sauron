"""The narration lint's word lists about people (game/dm/lint*.py): verbs that act, words that start sentences,
headings, numbers, and words that put someone elsewhere. Pure data."""

# Capitalised words that are never a name.
ALWAYS_CAPS = frozenset(
    """
    i i'm i'll i've i'd o oh ah ha hah ho hey hm hmm ooh oi eek phew aha huzzah hooray yes no alas bah pah mr mrs ms
    sir madam lady lord master mistress captain granny auntie uncle boss chief officer mayor doctor professor
    one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen twenty first second
    third fourth fifth chapter page part footnote
    """.split()
)
NAME_STOPWORDS = frozenset("the of a an and".split())

# Present-tense motion and action verbs: someone said to do one of these is said to be here, now.
MOTION_VERBS = frozenset(
    """
    arrives arriving walks walking runs running scurries scurrying stands standing grabs grabbing leaps leaping
    appears appearing steps stepping comes coming dives diving waves waving hurries hurrying dashes dashing rushes
    rushing races racing scampers scampering sneaks sneaking creeps creeping jumps jumping hops hopping climbs
    climbing enters entering bursts bursting pops popping peeks peeking hides hiding lurks lurking crouches
    crouching sits sitting waddles waddling marches marching strides striding storms storming wanders wandering
    trots trotting flutters fluttering flies flying swoops swooping charges charging bounds bounding tiptoes
    tiptoeing shuffles shuffling stomps stomping sprints sprinting snatches snatching shouts shouting points pointing
    """.split()
)
MOTION_WINDOW = 4

# A clause-initial word that is followed by one of these is a speaker, so it must be a known name.
SPEAKING = frozenset(
    """
    says said tells told squeaks squeaked grins grinned mutters muttered giggles laughs sniffs growls nods bows shrugs
    sighs gasps squeals whispers yells cries calls snaps hisses chirps
    """.split()
)
# Verbs a person or creature does: a first word followed by one is somebody's name ("Scratch tugs Nina's sleeve").
# Verbs that things do too ("Laughter bursts", "a page flies") are left out on purpose.
ACTOR_VERBS = frozenset(
    """
    walks runs scurries stands grabs leaps steps dives waves hurries dashes rushes races scampers sneaks creeps jumps
    hops climbs enters peeks hides lurks crouches sits waddles marches strides wanders trots tiptoes shuffles stomps
    sprints snatches shouts points tugs pulls pokes nudges holds carries clutches wears brandishes grips juggles
    """.split()
)
# Everything a person or creature can be said to do here, now (for someone who is not on the board).
ACTING = (
    MOTION_VERBS
    | SPEAKING
    | ACTOR_VERBS
    | frozenset("buzzes hums sings dances smiles beams frowns chuckles cackles winks sneezes wiggles wriggles".split())
)

# Common words that start a sentence and then speak or act: never names.
STARTERS = frozenset(
    "he she it they we you everyone everybody someone somebody nobody something nothing all both one each".split()
)
# Storybook inversions: "Up jumps Nib", "In walks Maple". The word after the verb is the one who acts.
INVERSIONS = frozenset(
    "up out in down off away over back here there now then along round around through forward inside outside "
    "below above on behind under".split()
)
# Words that often start a sentence (adverbs, adjectives, plain nouns): a first word among them is never a name.
COMMON_STARTS = frozenset(
    """
    meanwhile overhead nearby somewhere elsewhere suddenly still today tonight later soon once again instead perhaps
    maybe luckily sadly happily quick slow little tiny small big great loud soft sudden low high far near long short
    footsteps steps feet paws claws wings pages leaves bells birds bees voices crumbs flour feathers wind rain smoke
    dust laughter music silence sunlight shadows light dark crowds villagers heroes kobolds folk everything somewhere
    """.split()
)
# A short clause starting with one of these is a heading ("Chapter Three"); the clause after it is its title.
HEADING_WORDS = frozenset("chapter part page book volume act scene lesson rule entry footnote step section".split())
HEADING_LENGTH = 4

# "Nib peers at the well" looks from afar: "at" or "beside" after these is not standing there.
LOOKING = frozenset(
    """
    peers peer looks look glances glance stares stare gazes gaze points point glares glare squints squint waves wave
    shouts shout yells yell calls call nods nod winks wink grins grin smiles smile throws throw hurls hurl aims aim
    sniffs sniff laughs laugh squeaks squeak sneers sneer turns turn faces face gestures gesture leans lean
    reaches reach
    """.split()
)
# "Gorp waits at the old well": "at" or "by" after these says where the figure stands.
STAND_VERBS = frozenset(
    """
    stand stands standing stood wait waits waiting waited sit sits sitting sat lurk lurks lurking hide hides hiding
    crouch crouches crouching linger lingers lingering stay stays staying perch perches perched huddle huddles
    huddled gather gathers gathered hover hovers hovering freeze freezes frozen pause pauses rest rests is are was
    were remain remains loiter loiters cower cowers flutter flutters fluttering
    """.split()
)

# Words before a kind that make it a creature not on the board yet ("another kobold", "two more kobolds").
NEW_ONE = frozenset("another second third fourth fifth new extra hidden more".split())
NUMBERS = {
    word: n
    for n, word in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())
    if n > 1
}
# "A kobold hides in the bush": a creature of a kind said to hide somewhere is a new one (those here are named).
HIDING = frozenset("hides hiding lurks lurking crouches crouching peeks peeking".split())

# A clause with one of these speaks of somewhere else or another time: who acts in it is not said to be here.
ELSEWHERE_WORDS = frozenset("elsewhere meanwhile yesterday".split())
ELSEWHERE_PAIRS = frozenset(
    {
        ("far", "below"),
        ("far", "away"),
        ("far", "off"),
        ("back", "home"),
        ("at", "home"),
        ("back", "at"),
        ("back", "in"),
        ("down", "in"),
        ("over", "in"),
        ("long", "ago"),
        ("used", "to"),
        ("this", "morning"),
        ("last", "night"),
    }
)
