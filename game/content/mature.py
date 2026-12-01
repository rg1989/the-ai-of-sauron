"""A mature act (docs/notes/mature.md): a story for adults the players agree to in the lobby. The content's facts of it,
shared by the table, the DM's prompt, the snapshot and the check.

    RATING                      the one rating an act may name: "mature"
    NOTICE, AGREEMENT           the story card's and the lobby's plain words; the agreement names both heat levels
    PACES                       how fast a person warms: slow, steady, quick
    is_mature(content) -> bool
    romance_of(content, person_id) -> dict | None   the person's romance, only in a mature act
    courted(content) -> [Person]                     the people of a mature act who have a romance, in the act's order
    cards(content) -> [card id]                      the interlude cards the act's romances name
    card_file(act_id, card) -> "art/cutscenes/<act>/<card>.jpg"
"""

from game.content.model import Content, Person

RATING = "mature"
NOTICE = "A story for adults: desire, nudity and sex are part of it."
AGREEMENT = (
    "I am an adult and I agree to a mature story. The host chooses how its intimate scenes are told, and may change "
    "it in play: Veiled (a scene of sex is one line, then it cuts away) or Explicit (it is played openly and at "
    "length, in plain explicit words)."
)
PACES = ("slow", "steady", "quick")


def is_mature(content: Content) -> bool:
    return getattr(content.act, "rating", "") == RATING


def romance_of(content: Content, person_id: str) -> dict | None:
    if not is_mature(content):
        return None
    person = content.act.people.get(person_id)
    found = getattr(person, "romance", None)
    return found if isinstance(found, dict) else None


def courted(content: Content) -> list[Person]:
    return [person for person in content.act.people.values() if romance_of(content, person.id)]


def cards(content: Content) -> list[str]:
    found = [romance_of(content, person.id).get("card") for person in courted(content)]
    return list(dict.fromkeys(card for card in found if isinstance(card, str) and card))


def card_file(act_id: str, card: str) -> str:
    return f"art/cutscenes/{act_id}/{card}.jpg"
