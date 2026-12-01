"""Scene: the vocabulary of one board for the narration lint (game/dm/lint*.py): who may be named, who is here,
what each figure shows, what lies around, and the named places with their squares. Built by scene_of (scene_words.py
holds the word sets taken from the content).
"""

from dataclasses import dataclass, field

from game.content import critters
from game.content.model import Content
from game.dm.board_text import named_places
from game.dm.scene_words import (
    act_text,
    catalogue_words,
    common_words,
    ground_item_words,
    name_parts,
    place_words,
    scenery_words,
    shown_words,
    title_words,
    zone_words,
)
from game.dm.words import MULTI_THINGS, THINGS, bare, singular
from game.dm.words_who import ALWAYS_CAPS
from game.rules import defeat, sight
from game.state.model import Cell, Figure, Game

ARTICLES = ("the", "a", "an")
PLURAL_SUBJECTS = frozenset("they both everyone everybody".split())


@dataclass
class Scene:
    """What one board lets a line name. Words are lower-case; thing words are singular."""

    here: list[Figure]
    allowed: set[str]  # words that may be capitalised
    mentionable: set[str]  # allowed words that name nobody on the board: they may be spoken of, never act here
    common: set[str]  # words the content writes in lower case: a first word among them is not a name
    here_parts: dict[str, Figure]  # a part of a name -> the figure standing here
    known_parts: dict[str, str]  # a part of a name -> the full name of someone known who is in another zone or none
    kinds: dict[str, str]  # a kind's word -> the kind
    things: set[str]
    owned: dict[str, set[str]]  # figure id -> the words its holds, wears and looks show
    scenery: set[str]  # what stands here as part of the zone: tiles, sets, named places
    lying: set[str]  # the ground items here
    places: list[tuple[tuple[str, ...], Cell]]
    other_zones: set[str]  # words of other zones' names: a clause naming one speaks of elsewhere
    caught_parts: dict[str, str]  # a part of a name -> the full name of a creature caught (slain, rested) in this zone
    living: set[str]  # the words of who stands here: names, kinds and what they show (a toad on a shoulder)
    gone_as: dict[str, str] = field(default_factory=dict)  # the full name of a creature gone here -> its status
    gone_own: dict[str, str] = field(default_factory=dict)  # that name -> its own words for its end (defeat.own_words)
    defeat: str = "catch"  # the act's defeat mode (game/rules/defeat.py)

    def allows(self, word: str) -> bool:
        low = bare(word).lower().replace("’", "'").replace("‘", "'")
        return low in self.allowed or singular(low) in self.allowed

    def figure_named(self, word: str) -> Figure | None:
        return self.here_parts.get(word.lower()) if word[:1].isupper() else None

    def absent_name(self, word: str) -> str | None:
        low = word.lower()
        return None if low in self.here_parts else self.known_parts.get(low)

    def caught_name(self, word: str) -> str | None:
        return self.caught_parts.get(word.lower())

    def shows_living(self, word: str) -> bool:
        return word in self.living

    def has(self, fig: Figure, thing: str) -> bool:
        return all(part in self.owned[fig.id] for part in thing.split())

    def anyone_has(self, thing: str) -> bool:
        return any(self.has(f, thing) for f in self.here)

    def on_ground(self, thing: str) -> bool:
        return all(part in self.scenery | self.lying for part in thing.split())

    def lies_here(self, thing: str) -> bool:
        return all(part in self.lying for part in thing.split())

    def count_of(self, kind: str) -> int:
        return sum(1 for f in self.here if f.kind == kind)

    def things_at(self, clause: list[str]) -> list[tuple[str, str, int]]:
        """Every thing word of the clause: (as written, its singular, its index)."""
        found = []
        for at, word in enumerate(clause):
            pair = (word.lower(), clause[at + 1].lower()) if at + 1 < len(clause) else None
            if pair in MULTI_THINGS:
                found.append((" ".join(pair), " ".join(pair), at))
            elif singular(bare(word)) in self.things:
                found.append((bare(word).lower(), singular(bare(word)), at))
        return found

    def things_in(self, clause: list[str], start: int, end: int) -> list[tuple[str, str, int]]:
        return [(written, thing, at) for written, thing, at in self.things_at(clause) if start <= at < end]

    def owners_before(self, clause: list[str], at: int) -> list[Figure]:
        """The figures named before the word at, in the clause's order; none before a plural ("Nina, they...")."""
        found: list[Figure] = []
        for word in reversed(clause[:at]):
            if word.lower() in PLURAL_SUBJECTS:
                break
            fig = self.figure_named(bare(word))
            if fig is not None and fig not in found:
                found.insert(0, fig)
        return found

    def subjects_before(self, clause: list[str], at: int) -> list[Figure]:
        """The nearest figure named before at, with those joined to it by 'and' (Nib and Gorp)."""
        for j in range(at - 1, -1, -1):
            fig = self.figure_named(bare(clause[j]))
            if fig is None:
                continue
            found = [fig]
            while j >= 2 and clause[j - 1].lower() == "and" and self.figure_named(bare(clause[j - 2])):
                found.append(self.figure_named(bare(clause[j - 2])))
                j -= 2
            return found
        return []

    def place_at(self, words: list[str]) -> tuple[str, list[Cell]] | None:
        """The named place the words start with (the longest match) and every square of that name."""
        low = [bare(w).lower() for w in words]
        while low and low[0] in ARTICLES:
            low = low[1:]
        best: tuple[str, ...] = ()
        for name, _ in self.places:
            if len(name) > len(best) and tuple(low[: len(name)]) == name:
                best = name
        if not best:
            return None
        return "the " + " ".join(best), [cell for name, cell in self.places if name == best]


def scene_of(game: Game, content: Content) -> Scene:
    shown = sight.in_sight(game, content)
    here = [f for f in game.here() if f.id in shown]  # who the party sees: nobody else acts where it looks
    here_parts = {part: fig for fig in here for part in name_parts(fig.name)}
    known = [(p.id, p.name) for p in content.act.people.values()] + [(f.id, f.name) for f in game.figures.values()]
    # Someone caught or gone in this zone was here a moment ago: telling their burst is not "not here".
    here_ids = {f.id for f in game.figures.values() if f.zone == game.zone and (f.status != "here" or f.id in shown)}
    known_parts = {part: name for fid, name in known if fid not in here_ids for part in name_parts(name)}
    names = {part for _, name in known for part in name_parts(name)}
    places, possessors = zone_words(content)
    catalogue = catalogue_words(content)
    titles = title_words(act_text(content))
    kinds = {singular(word): kind for kind, entry in content.kinds.items() for word in (kind, entry.get("name", kind))}
    zone = content.zones[game.zone]
    plain = places | catalogue | names | set(ALWAYS_CAPS) | set(kinds) | set(THINGS)
    return Scene(
        here=here,
        allowed=names | set(ALWAYS_CAPS) | titles | places | possessors | catalogue,
        mentionable=(titles | possessors) - plain,
        common=common_words(content),
        here_parts=here_parts,
        known_parts=known_parts,
        kinds=kinds,
        things=set(THINGS) | {w for w in catalogue if w not in kinds},
        owned={f.id: shown_words(f, content) for f in here},
        scenery=scenery_words(zone, content),
        lying=ground_item_words(game, content),
        places=[(place_words(name), cell) for name, cell in named_places(zone)],
        other_zones=_other_zone_words(game, content),
        caught_parts=_caught_parts(game),
        gone_as={f.name: f.status for f in game.figures.values() if f.zone == game.zone and defeat.gone(f)},
        gone_own=_gone_own(game, content),
        defeat=defeat.mode(content),
        living=_living_words(here, content) | _critter_words(game, content),
    )


def _gone_own(game: Game, content: Content) -> dict[str, str]:
    owns = defeat.own_words(content)
    gone = [f for f in game.figures.values() if f.zone == game.zone and defeat.gone(f)]
    return {f.name: own for f in gone if (own := defeat.own_of(owns, f.id, f.status))}


def _caught_parts(game: Game) -> dict[str, str]:
    caught = [f for f in game.figures.values() if f.zone == game.zone and defeat.gone(f)]
    return {part: f.name for f in caught for part in name_parts(f.name)}


def _living_words(here: list[Figure], content: Content) -> set[str]:
    found: set[str] = set()
    for fig in here:
        found |= {singular(part) for part in name_parts(f"{fig.name} {fig.kind}")}
        found |= shown_words(fig, content)
    return found


def _critter_words(game: Game, content: Content) -> set[str]:
    """The critters the zone lists live on its board (docs/decisions.md section 7): "a rat scurries past" is shown."""
    return {singular(kind) for kind in critters.in_zone(content, game.zone)}


def _other_zone_words(game: Game, content: Content) -> set[str]:
    own = set(place_words(content.zones[game.zone].name))
    found: set[str] = set()
    for zone_id, zone in content.zones.items():
        if zone_id != game.zone:
            found |= set(place_words(zone.name)) - own
    return found
