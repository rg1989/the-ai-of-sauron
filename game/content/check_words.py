"""No text promises a prop the board cannot show where the text is read (docs/SPEC.md section 3; "sunglasses").

    problems(content) -> list[str]
    props_in(text) -> set[str]                    the PROPS a text names ("pies" counts as "pie")
    shown_in(content, zone_id) -> set[str]        the PROPS the board shows in one built zone

Two rules:
- A person's persona names only props that person shows: in its `looks` or the items it holds or wears.
- Every other text names only props the board shows where it is read. A zone's own texts (about, places, objects,
  exits) and a cutscene are read in one zone: what the people placed there show (looks, holds, wears, what they
  can hand out), the companion who follows the party, and the zone's sets. The opening is read in the start zone. A
  cutscene that may play anywhere names only what every zone shows. The rest (prologue, rules, facts, quests, what
  people know) may name what any built zone shows. A ready hero's gear never counts: who plays is not known.
Which figure a sentence gives a prop to is the DM lint's job (game/dm/lint.py); this check works per zone.
"""

import re

from game.content.check_board import scene_zone
from game.content.model import Content
from game.content.setpieces import load_sets, set_ids

# Things a model or a prop would have to show. Words with an everyday second meaning (staff, bow, watch, map,
# chest, rock) are left out, or kept only in a phrase ("lucky rock"), so that "the Company's staff" is no weapon.
PROPS = (
    "pie", "sunglasses", "goggles", "spectacles", "glasses", "hat", "cap", "helmet", "crown", "teacup", "basket",
    "rolling pin", "scissors", "needle", "knitting", "clipboard", "quill", "abacus", "pickaxe", "lantern", "sword",
    "dagger", "shield", "lute", "spellbook", "contract", "bell", "hourglass", "button", "pocket watch", "pigeon",
    "hankie", "handkerchief", "satchel", "sling", "mace", "ladder", "speaking-tube", "speaking tube", "toad",
    "potion", "monocle", "umbrella", "wand", "cloak", "bucket", "rope", "spoon", "mop", "apple", "trunk",
    "glitter", "lucky rock",
)  # fmt: skip
_PATTERNS = {word: re.compile(rf"\b{re.escape(word)}(s|es)?\b", re.I) for word in PROPS}


def props_in(text: str) -> set[str]:
    return {word for word, pattern in _PATTERNS.items() if pattern.search(text or "")}


def problems(content: Content) -> list[str]:
    out = []
    for person in content.act.people.values():
        unshown = props_in(person.persona) - props_in(person_shows(content, person))
        out += [
            f"person {person.id}: the persona names {word}, which the figure does not show" for word in sorted(unshown)
        ]
    shown = {zone_id: shown_in(content, zone_id) for zone_id in content.zones}
    anywhere = set().union(*shown.values()) if shown else set()
    everywhere = set.intersection(*shown.values()) if shown else set()
    for zone_id, where, text in texts(content):
        pool = anywhere if zone_id == "*" else everywhere if zone_id is None else shown.get(zone_id, set())
        place = "" if zone_id in ("*", None) else f" in {zone_id}"
        out += [
            f"{where}: names {word}, which nothing{place} on the board shows" for word in sorted(props_in(text) - pool)
        ]
    return out


def item_words(content: Content, held: dict) -> str:
    item = content.items.get(held.get("item"), {})
    return " ".join([item.get("name", ""), *item.get("words", [])])


def person_shows(content: Content, person) -> str:
    held = list(person.holds.values()) + list(person.wears.values())
    return " ".join([person.looks, *(item_words(content, entry) for entry in held)])


def shown_in(content: Content, zone_id: str) -> set[str]:
    """The props the board shows in a zone: its people and the companion, what they can hand out, its sets."""
    here = [p for p in content.act.people.values() if p.zone == zone_id or p.follows == "party"]
    parts = [person_shows(content, person) for person in here]
    parts += [item_words(content, {"item": item}) for person in here for item in person.stock]
    sets = load_sets(f"{content.root}/kit/sets")
    zone = content.zones.get(zone_id)
    if zone:
        parts += [sets.get(set_id, {}).get("about", "") for set_id in set_ids(zone.diorama)]
    return props_in(" ".join(parts))


def texts(content: Content) -> list[tuple[str | None, str, str]]:
    """(zone, where, text) for every text but personas. Zone "*": read anywhere; None: in every zone alike."""
    act = content.act
    start = next((entry["zone"] for entry in act.zones if entry.get("start")), "*")
    found = [("*", "prologue", act.prologue), (start, "opening", act.opening), ("*", "overview", act.overview)]
    found += [("*", f"house rule {n + 1}", rule) for n, rule in enumerate(act.house_rules)]
    found += [("*", f"public fact {n + 1}", fact) for n, fact in enumerate(act.public_facts)]
    found += [("*", f"quest {q.get('id')}", f"{q.get('name')}. {q.get('summary')}") for q in act.quests]
    for person in act.people.values():
        said = [*person.knows, *person.secrets, *person.ways.values()]
        found += [("*", f"person {person.id} (knows, secrets, ways)", " ".join(said))]
    for scene in act.cutscenes:
        lines = " ".join([scene.title, scene.beat, *(line["text"] for line in scene.lines)])
        found += [(scene_zone(content, scene.when), f"cutscene {scene.id}", lines)]
    for zone in content.zones.values():
        found += [(zone.id, where, text) for where, text in zone_texts(zone)]
    return found


def zone_texts(zone) -> list[tuple[str, str]]:
    found = [(f"zone {zone.id}", zone.about)]
    found += [
        (f"zone {zone.id}: place {place.get('name')}", f"{place.get('name')}. {place.get('about', '')}")
        for place in zone.places
    ]
    for entry in zone.objects.values():
        finds = " ".join(find.get("text", "") for find in entry.get("finds", []))
        found.append(
            (
                f"zone {zone.id}: object {entry.get('name')}",
                " ".join([entry.get("name", ""), *entry.get("uses", []), finds]),
            )
        )
    found += [(f"zone {zone.id}: exit {way.label}", f"{way.label}. {way.closed or ''}") for way in zone.exits.values()]
    return found
