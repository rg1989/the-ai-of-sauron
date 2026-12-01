"""A tiny Thimblewick for the DM tests, built from the dataclasses (the real content is written elsewhere).

Well Lane: Nib (two pies) and Gorp (one pie) by the old well. Roman and Nina at the Inkwell Tower's door, Folio
with them. The Professor inside the tower. Snikk in the Underburrow. Maple is in the act but has no figure.
Dottie is a ready hero nobody plays. Penny and Queen Buzzbelle are named only in a quest's text.
"""

from dataclasses import replace

from game.content.model import Act, Content, Cutscene, Door, Exit, Person, Zone
from game.dm.lint import lint
from game.dm.reply import Say
from game.state.model import Attack, Fight, Figure, Game, GroundItem, Held, Line, Seat

CLAWS = {"id": "claws", "name": "claws", "to_hit": 4, "damage": "1d4+2", "reach": 1, "use": "claws"}
KOBOLD_STATS = {"hp": 5, "ac": 12, "speed": 6, "init": 2, "attacks": [CLAWS]}


def person(pid, name, kind, zone, cell, side, **more) -> Person:
    return Person(
        id=pid, name=name, kind=kind, model=f"runaway-bestiary/{pid}", zone=zone, cell=cell, side=side,
        voice=pid, stats=more.pop("stats", {"hp": 4, "ac": 10, "speed": 6}), **more,
    )  # fmt: skip


PEOPLE = {
    "nib": person(
        "nib", "Nib", "kobold", "thimblewick", (10, 22), "foe", group="pie-thieves", talks=False,
        stats=KOBOLD_STATS, holds={"right": {"item": "pie"}, "left": {"item": "pie"}},
        persona="Head of Pie Acquisitions. Self-important, fast, squeaky.",
        ways={"beat": "Knock both pies from his claws.", "befriend": "Admire his clipboard.",
              "trick": "Convince him the pies are cursed."},
        flees={"when": "alone", "to": "J24", "exit": "J26", "then": {"zone": "underburrow", "cell": "G9"}},
    ),
    "gorp": person(
        "gorp", "Gorp", "kobold", "thimblewick", (11, 22), "foe", group="pie-thieves", stats=KOBOLD_STATS,
        holds={"right": {"item": "pie"}}, persona="Nib's nervous cousin. Mumbles, apologises.",
        ways={"beat": "Make him drop the pie.", "befriend": "Share a crumb.", "trick": "Point and shout 'Maple!'."},
    ),
    "quillfeather": person(
        "quillfeather", "Professor Barnaby Quillfeather", "person", "thimblewick", (6, 8), "friend",
        persona="The absent-minded keeper of the Grand Bestiary. Sneezes when worried.",
    ),
    "folio": person(
        "folio", "Folio", "person", "thimblewick", (9, 16), "friend", follows="party",
        persona="The Grand Bestiary itself: a talking book, bossy and proud. Talks in chapters (Chapter One...).",
    ),
    "maple": person(
        "maple", "Maple Crumbsworth", "person", "thimblewick", (25, 25), "friend",
        persona="The baker of Thimblewick. Warm, flour on everything.",
    ),
    "snikk": person(
        "snikk", "Snikk", "kobold", "underburrow", (20, 19), "neutral", posted=True, stats=KOBOLD_STATS,
        persona="Boss of the Toll-Bridge Company. Fast-talking, salesy.",
    ),
}  # fmt: skip

ACT = Act(
    id="runaway-bestiary",
    name="The Runaway Bestiary",
    overview="The Grand Bestiary sneezed its pages all over the Dappled Downs during Bloomfest.",
    tone="Warm, silly, storybook.",
    intensity="gentle",
    prologue="Once upon a sneeze, in Thimblewick...",
    opening="You stand at the door of the Inkwell Tower.",
    house_rules=(
        "Nobody dies in the Dappled Downs. A creature at 0 HP is caught: its page flies home to Folio.",
        "Kobolds steal pies; that is the whole crime.",
    ),
    public_facts=("Well Lane runs past the old well.", "The Underburrow lies below the old well."),
    zones=({"zone": "thimblewick", "opens": "start", "start": True}, {"zone": "underburrow", "opens": "start"}),
    people=PEOPLE,
    companion="folio",
    quests=(
        {"id": "pie-panic", "name": "Pie Panic", "summary": "Get Maple's pies back.", "giver": "maple"},
        {"id": "balloons", "name": "Lost Balloons", "summary": "Find Penny's balloons; Queen Buzzbelle wants them."},
    ),
    cutscenes=(
        Cutscene(
            id="toll-gate",
            title="The Toll-Bridge Company",
            when={"enter": "underburrow"},
            backdrop="x.jpg",
            lines=({"by": "snikk", "mood": "salesy", "text": "Welcome, welcome! One copper a step!"},),
        ),
    ),  # fmt: skip
    ready_heroes=("roman", "nina", "dottie"),
)

ROWS = tuple("." * 30 for _ in range(30))
THIMBLEWICK = Zone(
    id="thimblewick",
    name="Thimblewick",
    width=30,
    height=30,
    rows=ROWS,
    legend={".": "grass", "x": "crate"},
    light=40,  # the whole field is in sight: these tests are about words, not sight (tests/rules/test_sight.py)
    doors=(Door(cells=((8, 14),), name="the Inkwell Tower's door"), Door(cells=((25, 10),), name="a cottage door")),
    exits={
        (9, 25): Exit(cell=(9, 25), label="The Underburrow (down the old well)", zone="underburrow", arrive=(6, 8)),
        (27, 0): Exit(cell=(27, 0), label="The Glimmerwood", zone="glimmerwood", closed="The Glimmerwood is not open."),
    },
    objects={
        (9, 23): {"name": "The old well", "uses": ["Peer down it"]},
        (20, 5): {"name": "The Bloomfest maypole", "uses": ["Climb it"]},
        (12, 13): {"name": "The Missing Pages board", "uses": ["Read the notices"]},
    },
    diorama={
        "buildings": [{"id": "inkwell-tower", "recipe": "tower", "box": [3, 3, 8, 10]}],
        "models": [{"set": "stall-produce", "at": [13.5, 20.5]}, {"set": "apple-pile", "at": [28.2, 28.4]}],
    },
    about="A village of round doors and flower boxes, dressed for the Bloomfest in bunting.",
    places=(
        {"name": "Well Lane", "at": (10, 23), "about": "A cobbled yard behind the bakery, with a trail of pie crumbs."},
        {"name": "The Bloomfest Square", "at": (20, 6), "about": "Cobbles round a ribboned maypole."},
    ),
)
UNDERBURROW = Zone(id="underburrow", name="The Underburrow", width=24, height=24, rows=ROWS[:24], legend={})

ITEMS = {
    "pie": {"name": "pie", "words": ["pie", "pies"], "slot": "hand", "use": "food", "skin": "pie-berry"},
    "quarterstaff": {"name": "quarterstaff", "words": ["staff", "quarterstaff"], "slot": "hand", "use": "staff"},
    "dagger": {"name": "dagger", "words": ["dagger", "daggers"], "slot": "hand", "use": "dagger"},
    "cloak": {"name": "cloak", "words": ["cloak"], "slot": "back", "use": "wear"},
}
KINDS = {"kobold": {"name": "kobold", "model": "creatures/kobold", "size": "small", "spawnable": True}}
FIGURES = {
    "runaway-bestiary/nib": {"looks": "a rust-red kobold with a clipboard at his hip and a quill behind his ear"},
    "runaway-bestiary/folio": {"looks": "a big, battered leather book with a gold clasp"},
}

CONTENT = Content(
    root="/nowhere",
    world={"id": "dappled-downs", "name": "The Dappled Downs"},
    act=ACT,
    zones={"thimblewick": THIMBLEWICK, "underburrow": UNDERBURROW},
    figures=FIGURES,
    kinds=KINDS,
    items=ITEMS,
    skins={},
    voices={},
    heroes={
        "roman": {"name": "Roman", "species": "Human", "class": "Wizard", "inventory": ["rope", "lantern"]},
        "dottie": {"name": "Dottie Ironmuffin", "species": "Dwarf", "class": "Cleric"},
    },
)


def figure(fid, name, kind, cell, side, **more) -> Figure:
    return Figure(
        id=fid, name=name, kind=kind, model=f"runaway-bestiary/{fid}", zone=more.pop("zone", "thimblewick"),
        cell=cell, side=side, hp=more.pop("hp", 5), max_hp=more.pop("max_hp", 5), ac=12, speed=6, **more,
    )  # fmt: skip


def figures() -> dict[str, Figure]:
    staff = Attack(id="staff", name="quarterstaff", to_hit=5, damage="1d6+3", use="staff")
    found = [
        figure("roman", "Roman", "human", (9, 15), "hero", hp=9, max_hp=9, seat=1, attacks=[staff],
               holds={"right": Held("quarterstaff")}, wears={"back": Held("cloak")}, looks="a tall wizard"),
        figure("nina", "Nina", "halfling", (10, 15), "hero", hp=8, max_hp=8, seat=2,
               holds={"right": Held("dagger")}),
        figure("nib", "Nib", "kobold", (10, 22), "foe", group="pie-thieves",
               holds={"right": Held("pie"), "left": Held("pie")}, looks=FIGURES["runaway-bestiary/nib"]["looks"]),
        figure("gorp", "Gorp", "kobold", (11, 22), "foe", group="pie-thieves", holds={"right": Held("pie")}),
        figure("folio", "Folio", "person", (9, 16), "friend", follows="party",
               looks=FIGURES["runaway-bestiary/folio"]["looks"]),
        figure("quillfeather", "Professor Barnaby Quillfeather", "person", (6, 8), "friend"),
        figure("snikk", "Snikk", "kobold", (20, 19), "neutral", zone="underburrow", posted=True),
    ]  # fmt: skip
    return {f.id: f for f in found}


def make_game(**changes) -> Game:
    game = Game(
        id="g-test",
        world="dappled-downs",
        act="runaway-bestiary",
        zone="thimblewick",
        phase="play",
        zones_open=["thimblewick", "underburrow"],
        seats=[Seat(1, "roman", "host", "Roman"), Seat(2, "nina", "c-7f3a", "Nina")],
        figures=figures(),
        ground=[],
        quests={"pie-panic": "open"},
    )
    return replace(game, **changes)


def fighting_game() -> Game:
    game = make_game()
    game.fight = Fight(order=["roman", "gorp", "nina", "nib"], round=2, at=0, action_used=True, move_left=4)
    return game


def with_ground(game: Game) -> Game:
    game.ground.append(GroundItem(id="g3", item="pie", zone="thimblewick", cell=(11, 23)))
    return game


def with_log(game: Game, count: int) -> Game:
    for n in range(count):
        game.log.append(Line(seq=n, by="narrator", name="Narrator", text=f"Line number {n}."))
    return game


# Lint helpers


def narrate(text, game=None):
    return lint(Say("narrator", text), game or make_game(), CONTENT)


def spoken(by, text, game=None):
    return lint(Say(by, text), game or make_game(), CONTENT)


def has(problems, words):
    return any(words in p for p in problems)
