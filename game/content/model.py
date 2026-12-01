"""What the content files hold once loaded: frozen dataclasses (docs/contracts.md section 1).

game/content/load.py builds these from content/; game/content/check.py checks them; nothing changes them in play.
"""

from dataclasses import dataclass, field

Cell = tuple[int, int]

# Tiles a figure cannot stand on, and tiles that block sight (ported from the old dm/rules/maps.py and fog.py).
BLOCKING = frozenset(
    "wall cave-wall door-closed water-deep tree rock pillar pit cliff-edge statue table bar-counter barrel crate "
    "chest altar coffin bed fire hearth railing window bookshelf".split()
)
ROUGH = frozenset("mud swamp water-shallow rubble bush chair bench".split())
SIGHT_BLOCKING = frozenset("wall cave-wall tree pillar statue bookshelf door-closed window".split())


@dataclass(frozen=True)
class Exit:
    cell: Cell
    label: str  # "The Underburrow (down the old well)"
    zone: str
    arrive: Cell | None = None  # where the way back stands in the other zone
    closed: str | None = None  # why it does not open now


@dataclass(frozen=True)
class Door:
    """A door of a zone (docs/contracts.md section 1.3; game/rules/doors.py opens a story lock)."""

    cells: tuple[Cell, ...]
    name: str
    lock: int = 0  # 0: not locked; else the DC to pick or force it (nothing in play opens such a lock)
    opens: bool = False  # a story lock ({"key": ...}): its key, or its keeper's word (the DM's unlock), opens it
    key: str | None = None  # the item that opens a story lock (None: only its keeper's word)
    kept_by: tuple[str, ...] = ()  # the people of the act who keep it

    @property
    def locked(self) -> bool:
        return bool(self.lock) or self.opens


@dataclass(frozen=True)
class Zone:
    id: str
    name: str
    width: int
    height: int
    rows: tuple[str, ...]
    legend: dict
    doors: tuple[Door, ...] = ()
    exits: dict = field(default_factory=dict)  # Cell -> Exit
    objects: dict = field(default_factory=dict)  # Cell -> {"name", "uses"}
    spawns: tuple[Cell, ...] = ()
    diorama: dict = field(default_factory=dict)
    blocked: frozenset = frozenset()  # squares under sets that block
    hides: frozenset = frozenset()  # squares under sets taller than a hero's eyes
    light: int = 6
    lights: tuple = ()  # ((square, reach), ...): its glowing sets while its lamps burn (game/content/setpieces.py)
    under_sets: frozenset = frozenset()  # every square under a set piece, blocking or not: no walk ends here
    about: str = ""  # the zone in a few sentences, for the DM (content package)
    places: tuple[dict, ...] = ()  # {"name", "about", "at": Cell}: the named places of the zone (content package)
    buildings: tuple = ()  # game/content/buildings.py Building: id, name, cells (shell and room), roofed
    long_rest: bool = False  # the party may take a long rest here (a village, an inn: game/rules/rest.py)
    music: dict = field(default_factory=dict)  # {"place", "explore", ...}: music/<place>/<mood>/ (check_music.py)
    ambience: str = ""  # its ambience loop: music/ambience/<name>/ ("": none; a name with no loop is silent)

    def on_map(self, cell: Cell) -> bool:
        x, y = cell
        return 0 <= x < self.width and 0 <= y < self.height

    def tile(self, cell: Cell) -> str:
        x, y = cell
        return self.legend.get(self.rows[y][x], "floor-stone")

    def walkable(self, cell: Cell, open_doors: frozenset = frozenset()) -> bool:
        """A figure may stand here. A door square is walkable when it is open (or when a walk opens it)."""
        if not self.on_map(cell) or cell in self.blocked:
            return False
        tile = self.tile(cell)
        if tile == "door":
            return True
        return tile not in BLOCKING

    def rough(self, cell: Cell) -> bool:
        return self.tile(cell) in ROUGH

    def blocks_sight(self, cell: Cell, open_doors: frozenset = frozenset()) -> bool:
        tile = self.tile(cell)
        if tile == "door":
            return cell not in open_doors
        return tile in SIGHT_BLOCKING or cell in self.hides


@dataclass(frozen=True)
class Person:
    """Someone the act places: a person, a creature or the companion."""

    id: str
    name: str
    kind: str  # a key of catalog/kinds.json, or "person"
    model: str  # a key of catalog/figures.json
    zone: str
    cell: Cell
    side: str
    voice: str
    stats: dict  # hp, ac, speed, init, attacks[]
    group: str | None = None
    posted: bool = False
    talks: bool = True
    sight: int = 4  # squares a hostile sees a hero within, in a clear line
    facing: int = 180  # degrees it faces when placed: 0 north, 180 south
    cone: int = 180  # degrees: the width of what it sees, centred on its facing
    blindsight: int = 0  # squares it notices all round (its kind's)
    holds: dict = field(default_factory=dict)  # "right" -> {"item", "skin"?}
    wears: dict = field(default_factory=dict)
    looks: str = ""
    persona: str = ""
    knows: tuple[str, ...] = ()
    secrets: tuple[str, ...] = ()
    ways: dict = field(default_factory=dict)  # beat, befriend, trick
    flees: dict | None = None  # {"when", "to", "exit", "then": {"zone", "cell"}}
    follows: str | None = None
    stock: tuple[str, ...] = ()  # item ids this person can hand out (give), not shown on the model
    stock_counts: dict = field(default_factory=dict)  # item id -> how many in all (absent: as many as wanted)
    life: tuple[dict, ...] | None = None  # ambient life (docs/decisions.md 2): None the default idle life, () still
    chats: tuple[dict, ...] = ()  # written exchanges it may start: {"with": person id | "anyone", "lines"} (2a)
    brushoffs: tuple[str, ...] = ()  # lines it says when it brushes off someone's chat (2a)
    snubbed: tuple[str, ...] = ()  # lines it says when its chat is brushed off or its partner walked away (2a)
    spared: str = ""  # nobody can harm them: the sentence a player reads when a blow is refused (game/rules/spared.py)
    boss: bool = False  # a fight that holds them plays the boss music (game/rules/music_mood.py)
    moves: tuple[dict, ...] = ()  # story moves: {"when": {"quest"}, "zone", "cell"} (game/rules/story_moves.py)
    gone: dict = field(default_factory=dict)  # a creature's own words for its end: {"slain"|"rested"|"caught": words}
    romance: dict | None = None  # a mature act: {draws, pace, refuses, jealous_of, card} (game/content/mature.py)
    voice_of: str = ""  # "none": no say at all; "few": a say of at most four words; "": any (game/dm/lint_voice.py)


@dataclass(frozen=True)
class Cutscene:
    id: str
    title: str
    when: dict
    backdrop: str
    lines: tuple[dict, ...]  # {"by", "mood", "text"}
    beat: str = ""
    stage: tuple[dict, ...] = ()  # {"who", "cell"}: walk there before the lines
    after: tuple[dict, ...] = ()  # {"who", "walk"}: walk away after
    music: dict = field(default_factory=dict)  # {"place", "mood"}: the track it plays (game/rules/music_mood.py)


@dataclass(frozen=True)
class Act:
    id: str
    name: str
    overview: str
    tone: str
    intensity: str
    prologue: str
    opening: str
    house_rules: tuple[str, ...]
    public_facts: tuple[str, ...]
    zones: tuple[dict, ...]  # {"zone", "opens", "start"?, "built"?}
    people: dict  # id -> Person
    companion: str | None
    quests: tuple[dict, ...]  # {"id", "name", "summary", "giver", "hidden", "done"?} (game/rules/quests.py)
    cutscenes: tuple[Cutscene, ...]
    ready_heroes: tuple[str, ...]
    levels: tuple[dict, ...] = ()  # milestones {"level", "pages" | "enter"} (game/rules/levels.py)
    intro: dict = field(
        default_factory=dict
    )  # {"title", "prologue", "opening"}: the opening's stills (game/table/jobs.py)
    cover: str = ""  # the story card's painting ("art/..."; docs/SPEC.md section 5b); the check makes sure it exists
    defeat: str = "catch"  # how a beaten creature leaves: catch (pages) | slay (game/rules/defeat.py)
    refuge: dict | None = None  # where a beaten party wakes: {"zone", "place", "line"} (game/table/refuge.py)
    role: str | None = None  # who tells the story and how it speaks: the DM's first words (None: today's role)
    rating: str = ""  # "mature": a story for adults, agreed to in the lobby (game/content/mature.py)
    mature: tuple[str, ...] = ()  # a mature act's own lines for the DM's mature block (game/dm/prompt_mature.py)
    brief: str = ""  # "near": the turn prompt tells what the people near the heroes know (game/dm/prompt_people.py)
    # the teller's words at each mood of its patience, accidents that fit this world (game/dm/prompt_patience.py)
    patience: dict | None = None
    style: dict | None = None  # the DM sliders a game starts at, slider id -> step 0..4 (game/rules/style.py)


@dataclass(frozen=True)
class Content:
    root: str
    world: dict
    act: Act
    zones: dict  # id -> Zone (built zones only)
    figures: dict  # model key -> catalog entry
    kinds: dict
    items: dict
    skins: dict
    voices: dict
    heroes: dict  # ready hero id -> frozen level-1 sheet (content/heroes/<id>.json)
    rules: dict = field(default_factory=dict)  # the SRD data of content/rules/: classes, species, ... ({} if none)


PORTRAITS = "art/portraits/runaway-bestiary"  # where a hero's portrait is when its sheet names none


def portrait_of(content: Content, hero_id: str) -> str:
    """The hero's portrait, a HUD picture under the project root: its sheet's `portrait` (content/heroes/<id>.json),
    else PORTRAITS/<id>.jpg. The content check makes sure the file exists (game/content/check_cards.py)."""
    own = (content.heroes.get(hero_id) or {}).get("portrait")
    return own if isinstance(own, str) and own else f"{PORTRAITS}/{hero_id}.jpg"
