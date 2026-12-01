"""Word lists for living things a narrator line may not invent (game/dm/lint_living.py). Pure data."""

# Creatures that are not catalogue kinds: one named in a narrator line must be shown by a figure here.
CREATURES = frozenset(
    """
    bee wasp hornet butterfly moth dragonfly ladybird ladybug beetle spider ant worm snail slug bird sparrow robin
    pigeon crow raven magpie owl duck duckling goose geese chicken hen rooster chick cat kitten dog puppy hound mouse
    mice rat frog toad newt lizard squirrel rabbit bunny hare fox hedgehog horse pony donkey cow sheep lamb goat pig
    piglet bat badger mole otter fish
    """.split()
)
# People in a crowd: refused when said to act here while no such figure stands here.
PEOPLE = frozenset(
    """
    villager villagers townsfolk townsperson crowd onlooker passerby bystander child children kid neighbour neighbor
    people folk guard farmer stranger
    """.split()
)
# "heads peek from round doors": unseen people looking out.
FACES = frozenset("heads faces".split())
PEEKING = frozenset("peek peeks peeking pop pops popping poke pokes poking appear appears appearing".split())
# Base forms of what a crowd does ("the villagers wave and cheer").
CROWD_ACTS = frozenset(
    """
    wave cheer peek gather watch stare gasp clap whisper murmur gawk point laugh appear turn shout call sing dance
    wander hurry rush crowd come step lean
    """.split()
)
# A creature word after one of these is not said to be here ("like a bee", "no bee").
NOT_HERE_BEFORE = frozenset("like than no not nor without".split())
# What a creature that fled shows of itself: "Gorp's ears perk up" says Gorp is here.
OWN_BODY = frozenset(
    "ear ears eye eyes nose snout tail claw claws paw paws whisker whiskers goggles head horns teeth".split()
)
# What a caught creature may still do in a line: burst, its pages fly.
BURSTING = frozenset(
    """
    bursts bursting burst flutters fluttering flutter flies flying fly swirls swirling scatters scattering explodes
    exploding pops popping vanishes vanishing whirls whirling dissolves dissolving
    """.split()
)
# Verbs that make a caught creature act on ("shall Nib lead you on").
LEADING = frozenset(
    """
    lead leads leading guide guides guiding show shows follow follows wait waits join joins stay stays take takes
    come comes go goes help helps
    """.split()
)
# Food, craft and object modifiers that make a creature word non-living ("roast duck", "goat cheese", "spider web").
NON_LIVING_BEFORE = frozenset(
    """
    roast roasted fried grilled baked smoked salted cured spiced stewed boiled braised poached broiled charred seared
    cold hot warm sliced diced minced chopped pickled dried stuffed cooked raw fresh tender crispy carved stone wooden
    painted bronze brass iron gold golden silver copper tin clay wax paper glass ceramic porcelain toy plush knitted
    stitched embroidered etched engraved sketched drawn
    """.split()
)
DISH_OF_BEFORE = frozenset(
    """
    plate bowl dish platter pot pan kettle smell scent aroma whiff taste slice piece bit scrap chunk leg wing breast
    side fillet steak chop cutlet broth soup stew pie tart sausage jerky roast
    """.split()
)
PRODUCT_AFTER = frozenset(
    """
    cheese milk butter cream soup stew pie tart broth meat flesh fat lard suet oil blood bone bones leg legs wing wings
    breast breasts chop chops cutlet cutlets steak steaks roast gravy stock sausage jerky egg eggs web webs silk nest
    nests hive hives hole holes burrow burrows den dens track tracks print prints trail trails feather feathers quill
    quills down fur pelt hide skin wool leather hair horn horns hoof hooves claw claws fang fangs tooth teeth shell
    shells scale scales tail tails cage coop pen sty house trap hook net pond hill mound dropping droppings dung song
    call eye eyes feet foot back knees ear ears dinner cradle chase
    """.split()
)
# Creature words that are often plain English verbs ("bats an eye", "Roman ducks behind the barrel").
CREATURE_VERBS = frozenset(
    "bat bats duck ducks fish fishes hound hounds worm worms dog dogs badger badgers fox foxes crow crows rat rats "
    "chicken chickens pig pigs".split()
)
ARTICLES_AND_DETS = frozenset(
    "a an the some this that these those one two three my his her its their our your every each any".split()
)
VERB_BEFORE = frozenset(
    """
    he she they i you we who does doesn't do don't did didn't never not barely hardly scarcely to can will won't would
    could must should may might and then
    """.split()
)
BAT_AFTER = frozenset("eye eyes eyelid eyelids lash lashes away aside at it them".split())
DUCK_AFTER = frozenset("behind under down low away out into past aside back".split())
FISH_AFTER = frozenset("out for in from".split())
