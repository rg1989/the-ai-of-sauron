"""The word sets a Scene (game/dm/scene.py) takes from the content: title words of the act's texts, place words
and the people places are named after, catalogue words, lower-case words, scenery and what figures show."""

from game.content.model import Content, Zone
from game.dm.board_text import named_places, set_abouts
from game.dm.words import WORD, bare, clauses, is_possessive, singular, words_of
from game.dm.words_who import NAME_STOPWORDS
from game.state.model import Figure, Game

ARTICLES = ("the", "a", "an")


def name_parts(name: str) -> list[str]:
    return [w.lower() for w in WORD.findall(name.replace("-", " ")) if w.lower() not in NAME_STOPWORDS]


def place_words(name: str) -> tuple[str, ...]:
    low = [bare(w).lower() for w in WORD.findall(name.replace("-", " "))]
    while low and low[0] in ARTICLES:
        low = low[1:]
    return tuple(low)


def title_words(text: str) -> set[str]:
    """Capitalised words of a text that are titles, not just a sentence's first word (Bestiary, Well Lane)."""
    found = set()
    for clause in clauses(text):
        for at, word in enumerate(clause):
            follows_title = _capital_after(clause, at)
            if word[:1].isupper() and (at > 0 or follows_title):
                found.update(part.lower() for part in bare(word).split("-"))
    return found


def _capital_after(clause: list[str], at: int) -> bool:
    """A capitalised word comes next, or after "of" or "the" (Well Lane, Head of Pie Acquisitions)."""
    rest = clause[at + 1 : at + 3]
    if rest and rest[0][:1].isupper():
        return True
    return len(rest) == 2 and rest[0] in ("of", "the") and rest[1][:1].isupper()


def act_text(content: Content) -> str:
    act = content.act
    texts = [act.name, act.overview, act.tone, act.prologue, act.opening, *act.house_rules, *act.public_facts]
    texts += [f"{q.get('name', '')}. {q.get('summary', '')}" for q in act.quests]
    for cut in act.cutscenes:
        texts += [cut.title, cut.beat, *[line.get("text", "") for line in cut.lines]]
    for person in act.people.values():
        texts += [person.persona, *person.knows, *person.ways.values()]
    texts.append(content.world.get("name", ""))
    return "\n".join(texts)


def zone_words(content: Content) -> tuple[set[str], set[str]]:
    """(place words, possessor words) of every zone's names. A possessor names whom a place is named after
    ("Penny's balloons"): it may be spoken of, but it is a place word only if it also stands without a possessive."""
    places: set[str] = set()
    possessors: set[str] = set()
    for zone in content.zones.values():
        names = [zone.name, *[name for name, _ in named_places(zone)], *[e.label for e in zone.exits.values()]]
        for name in names:
            plain, owners = _split_possessors(WORD.findall(name.replace("-", " ")))
            places |= plain
            possessors |= owners
    return places, possessors - places


def _split_possessors(tokens: list[str]) -> tuple[set[str], set[str]]:
    """The capitalised words up to and with a possessive token are its owner ("Dorrin Puffcap's diary")."""
    owners: set[str] = set()
    for at, token in enumerate(tokens):
        if not is_possessive(token):
            continue
        j = at
        while j >= 0 and tokens[j][:1].isupper():
            if tokens[j].lower() not in NAME_STOPWORDS:
                owners.add(bare(tokens[j]).lower())
            j -= 1
    plain = {bare(t).lower() for t in tokens} - owners
    return plain, owners


def catalogue_words(content: Content) -> set[str]:
    found = set(content.kinds) | {k.get("name", "") for k in content.kinds.values()}
    for item_id, item in content.items.items():
        found |= {item_id, item.get("name", ""), *item.get("words", [])}
    return {singular(w.lower()) for w in found if w}


def common_words(content: Content) -> set[str]:
    """Words the content writes in lower case (bunting, steps): never a name when they start a sentence."""
    texts = [act_text(content), *set_abouts(content).values()]
    for zone in content.zones.values():
        texts += [zone.about, *[p.get("about", "") for p in zone.places]]
    return {w.lower() for text in texts for w in WORD.findall(text) if w[:1].islower()}


def strings_of(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for v in value.values() for s in strings_of(v)]
    if isinstance(value, list | tuple):
        return [s for v in value for s in strings_of(v)]
    return []


def shown_words(fig: Figure, content: Content) -> set[str]:
    """What a figure shows: its held and worn items (ids, names, words), its looks, a hero's sheet."""
    texts = [fig.looks]
    for held in [*fig.holds.values(), *fig.wears.values()]:
        item = content.items.get(held.item, {})
        texts += [held.item, item.get("name", ""), *item.get("words", [])]
    if fig.side == "hero":
        texts += strings_of(content.heroes.get(fig.id, {}))
    return words_of(" ".join(texts))


def scenery_words(zone: Zone, content: Content) -> set[str]:
    """What stands here as part of the zone: its tiles, its named places and the kit's words for its sets."""
    abouts = set_abouts(content)
    texts = [name for name, _ in named_places(zone)] + list(zone.legend.values())
    texts += [abouts.get(model.get("set", ""), "") for model in zone.diorama.get("models", [])]
    return words_of(" ".join(texts))


def ground_item_words(game: Game, content: Content) -> set[str]:
    texts = []
    for g in game.ground:
        if g.zone == game.zone:
            item = content.items.get(g.item, {})
            texts += [g.item, item.get("name", ""), *item.get("words", [])]
    return words_of(" ".join(texts))
