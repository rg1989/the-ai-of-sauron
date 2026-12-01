"""The game state: one tree of plain dataclasses, the only truth (docs/SPEC.md section 4).

Positions are (x, y) squares, 0-based. Everything here is saved whole as JSON (game/state/store.py) and shown to
every screen as the snapshot (game/state/view.py). Nothing in this file talks to the network, the brain or a voice.
"""

from dataclasses import dataclass, field

Cell = tuple[int, int]

SIDES = ("hero", "friend", "foe", "neutral")
STATUSES = ("here", "caught", "slain", "rested", "gone")  # caught, slain, rested: game/rules/defeat.py
HANDS = ("right", "left")


@dataclass
class Held:
    """An item a figure holds, wears or carries, with its look (skin). No skin: the item's default."""

    item: str
    skin: str | None = None


@dataclass
class Attack:
    """One way a figure can attack. `use` picks the move on the board (staff, blade, dagger, bow, claws, food...)."""

    id: str
    name: str
    to_hit: int
    damage: str
    reach: int = 1
    range: int = 0
    kind: str = "melee"  # melee | ranged | spell
    use: str = "claws"
    roll: str = "attack"  # attack (against AC) | auto (always hits, rolls damage) | heal (restores hp to a friend)
    uses: int = 0  # a day; 0: at will. What is used is counted on the figure (Figure.used)
    bonus: bool = False  # it takes the bonus action (Fight.bonus_used), not the action
    free: bool = False  # it takes neither (Action Surge)
    feature: str = ""  # the class feature it uses (its uses are the sheet's: game/rules/features.py)
    aim: str = ""  # foe | friend | self; "" reads foe, or friend for a heal (game/state/view.py)
    spell: str = ""  # a spell of content/rules/spells.json, cast by game/rules/casting.py with a slot or for free
    level: int = 0  # the spell's level (0: a cantrip)
    type: str = ""  # the damage type (slashing, fire...): a target's Immunity and Resistance (game/rules/resist.py)


@dataclass
class Figure:
    """Anyone on a board: a hero, a person, a creature, the companion."""

    id: str
    name: str
    kind: str
    model: str
    zone: str
    cell: Cell
    side: str
    hp: int
    max_hp: int
    ac: int
    speed: int  # squares a turn
    init: int = 0
    attacks: list[Attack] = field(default_factory=list)
    checks: dict[str, int] = field(default_factory=dict)  # skill, ability or "<ability> save" -> bonus
    holds: dict[str, Held] = field(default_factory=dict)  # right | left
    wears: dict[str, Held] = field(default_factory=dict)  # head | back | ...
    looks: str = ""
    status: str = "here"
    facing: int = 180  # degrees; 0 faces north, 180 south
    posted: bool = False
    follows: str | None = None  # "party": walks with the party and goes through exits with it
    seat: int | None = None
    voice: str = ""
    group: str | None = None
    down: bool = False  # a hero at 0 HP: knocked silly until the fight ends
    pack: list[Held] = field(default_factory=list)  # carried, not shown on the model (the party card lists it)
    used: dict[str, int] = field(default_factory=dict)  # attack id -> uses spent (an attack with `uses`)
    sight: int = 4  # squares a hostile sees a hero within, in a clear line (docs/SPEC.md section 8a)
    cone: int = 180  # degrees: the width of what it sees, centred on its facing (game/rules/notice_rule.py)
    blindsight: int = 0  # squares it notices all round, its kind's (a gelatinous cube)
    sneaking: bool = False  # a hero walks quietly: only the near half of a foe's cone notices it
    inspired: int = 0  # a Bardic Inspiration die it holds (its sides), 0: none (game/rules/riders.py)
    # the spells that last on it: {"spell", "name", "by", "kind", "lasts", "conc", ...} (game/rules/spell_effects.py)
    effects: list[dict] = field(default_factory=list)
    concentrating: str = ""  # the spell it holds Concentration on ("": none)
    feels: int | None = None  # how it feels about the party: None no view yet, 0 hates .. 2 neutral .. 4 loves


@dataclass
class Seat:
    id: int
    hero: str
    owner: str | None = None
    owner_name: str = ""
    hero_name: str = ""  # the player's own name for the hero (the lobby); "" keeps the hero's (game/table/slots.py)


@dataclass
class GroundItem:
    id: str
    item: str
    zone: str
    cell: Cell
    skin: str | None = None


@dataclass
class Fight:
    order: list[str]
    round: int = 1
    at: int = 0
    action_used: bool = False
    move_left: int = 0
    moved: bool = False  # the current figure has moved this turn (Steady Aim: game/rules/feature_use.py)
    end_pending: bool = False  # End turn was pressed while the DM answered
    handled: bool = False  # the turn's one free object interaction (draw or stow a weapon) is used (docs/heroes.md 3)
    inits: dict[str, int] = field(default_factory=dict)  # figure id -> initiative total (a joiner is slotted by it)
    bonus_used: bool = False  # the turn's bonus action is used (docs/heroes.md section 1)
    once: list[str] = field(default_factory=list)  # once-a-turn features used this turn (sneak-attack, ...)
    aimed: bool = False  # Steady Aim: advantage on the next attack roll this turn
    light: str = ""  # the hand whose Light weapon made an attack this turn: the other hand may attack as a bonus
    vex: dict[str, list] = field(default_factory=dict)  # attacker -> [target, made this turn] (Vex, advantage)
    sapped: dict[str, str] = field(default_factory=dict)  # target -> attacker (Sap: disadvantage on its next attack)
    slowed: dict[str, str] = field(default_factory=dict)  # target -> attacker (Slow: 2 squares less speed)
    frosted: dict[str, str] = field(default_factory=dict)  # target -> caster (Ray of Frost: 2 squares less, apart)
    slotted: bool = False  # a spell slot was spent this turn: one a turn (SRD 5.2.1)
    smite: dict = field(default_factory=dict)  # {"target", "crit"}: the melee hit a smite may follow now
    shot: dict[str, int] = field(default_factory=dict)  # hero -> pieces of ammunition shot (game/rules/ammo.py)
    # the basic moves (game/rules/moves.py, marks.py): who dodges (until its next turn), who is disengaged (this
    # turn), who is hidden, foe -> the hero whose Help is on it, who has used its reaction this round
    dodging: list[str] = field(default_factory=list)
    disengaged: list[str] = field(default_factory=list)
    hidden: list[str] = field(default_factory=list)
    helped: dict[str, str] = field(default_factory=dict)
    reacted: list[str] = field(default_factory=list)
    reacting: str = ""  # the foe making an opportunity attack right now (game/rules/opportunity.py): "" when saved
    # the opening blow from an unnoticed square (game/rules/opening.py): {"by", "target"}, until it is rolled
    unseen: dict = field(default_factory=dict)

    @property
    def current(self) -> str:
        return self.order[self.at]


@dataclass
class Line:
    """One line of the story, kept for the DM's memory and the story log."""

    seq: int
    by: str  # a figure id, "narrator", or a hero id for a player's own words
    name: str
    text: str
    zone: str = ""  # the party's zone when it was said ("" in saves before play-2)
    seen_by: list[str] | None = None  # conscious non-hero figure ids in sight when it happened ([] = alone)


@dataclass
class Game:
    id: str
    world: str
    act: str
    zone: str
    phase: str = "lobby"  # menu (no game chosen: no world, act, zone or figures) | lobby | play
    v: int = 0
    seq: int = 0
    host: str | None = None
    zones_open: list[str] = field(default_factory=list)
    seats: list[Seat] = field(default_factory=list)
    figures: dict[str, Figure] = field(default_factory=dict)
    ground: list[GroundItem] = field(default_factory=list)
    fight: Fight | None = None
    cutscene: str | None = None
    pages: list[str] = field(default_factory=list)  # creature kinds whose page is home
    played: list[str] = field(default_factory=list)  # cutscene ids
    quests: dict[str, str] = field(default_factory=dict)  # quest id -> open | done
    noticed: list[str] = field(default_factory=list)  # groups that have noticed the party
    bested_by: list[str] = field(default_factory=list)  # foes that beat the party in their last fight (rematch)
    defeats: int = 0  # how often the whole party went down where the act has a refuge (game/table/refuge.py)
    doors_open: list[Cell] = field(default_factory=list)
    doors_open_by_zone: dict[str, list[Cell]] = field(default_factory=dict)  # other zones' open doors
    doors_unlocked: list[str] = field(default_factory=list)  # "<zone>:<first cell>" of each lock opened for good
    moved: list[str] = field(
        default_factory=list
    )  # "<person>:<n>": the act's story moves made (game/rules/story_moves.py)
    ground_made: int = 0  # ground items made so far: the next one is "g<ground_made + 1>" (ids are never reused)
    flags: dict[str, str] = field(default_factory=dict)
    greeted: list[str] = field(default_factory=list)  # the act's people met who spoke first (table/greeting.py)
    style: dict[str, int] = field(default_factory=dict)  # the host's DM sliders, slider id -> step (rules/style.py)
    known: dict[str, str] = field(default_factory=dict)  # zone id -> the squares seen there once (game/rules/sight.py)
    log: list[Line] = field(default_factory=list)
    # the table's level (game/rules/difficulty.py): "standard" is the numbers as written, so made-up boards keep
    # theirs; a new game starts at "story" (game/table/setup.py); an older save: game/state/store.py _old_level
    difficulty: str = "standard"
    mode: str = "multiplayer"  # solo: only the host takes heroes | multiplayer (docs/SPEC.md section 5b)
    # hero id -> the character (a deep copy of content/heroes/<id>.json at Begin; docs/heroes.md section 1). Where
    # its things are stays on the figure (holds, wears, pack); game/rules/sheet.py derives the numbers
    sheets: dict[str, dict] = field(default_factory=dict)
    rest: str | None = None  # the party is resting: "short" | "long" (game/rules/rest.py); the next deed ends it
    rested: bool = False  # a long rest was taken, and no fight or travel since: no other yet (game/rules/rest.py)
    # the DM's ready replies for the players (game/dm/replies.py): emptied at a fight's start and each turn change
    replies: list[str] = field(default_factory=list)
    # a mature act (game/state/romance.py): the host's level for its intimate scenes, the players who agreed to it
    # in the lobby, person id -> hero id -> bond (warm, close, lover; stranger is not kept), the interlude open now
    heat: str = "veiled"
    agreed: list[str] = field(default_factory=list)
    bonds: dict[str, dict[str, str]] = field(default_factory=dict)
    interlude: dict | None = None  # {"hero", "with": [person ids], "card"} from its open beat to its close beat
    # "<person>:<hero>" -> the DM's replies to that hero's words in which that person spoke, and that count when the
    # bond last moved up (a romance's pace: game/table/romance_pace.py)
    talks: dict[str, int] = field(default_factory=dict)
    bond_up: dict[str, int] = field(default_factory=dict)
    handed: dict[str, int] = field(default_factory=dict)  # "<person>:<item>" -> handed out of a counted stock
    # the DM's patience (game/rules/patience.py): hero id -> its player's count of fooling around (none: 0), the
    # mishaps that hero had, the d20 rolls it still makes at a disadvantage (a jinx); and the judged line the DM
    # answers now, {"hero", "score", "mishap"} (game/table/patience_step.py), None when there is nothing to tell
    patience: dict[str, int] = field(default_factory=dict)
    mishaps: dict[str, int] = field(default_factory=dict)
    jinxed: dict[str, int] = field(default_factory=dict)
    judged: dict | None = None

    def here(self) -> list[Figure]:
        """Every figure standing on the party's zone."""
        return [f for f in self.figures.values() if f.zone == self.zone and f.status == "here"]

    def heroes(self) -> list[Figure]:
        return [f for f in self.figures.values() if f.side == "hero"]

    def seat_of(self, hero_id: str) -> Seat | None:
        return next((s for s in self.seats if s.hero == hero_id), None)
