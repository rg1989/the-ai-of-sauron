"""What a person can hand out (a person's `stock`, docs/contracts.md section 1.2): Maple's pies are as many as the
story wants; a stock entry `{"item": "hand-mirror", "count": 1}` is that many in all (Person.stock_counts). What a
counted stock has handed out is kept in Game.handed, "<person>:<item>" -> how many.

    left(game, person, item) -> int | None       how many are left (None: as many as wanted; 0: none)
    in_stock(game, content, person) -> [item]    the stock items of the catalogue with one left, in stock order
    hand_out(game, person, item) -> str | None   one more handed out; the reason when none is left
    offered(game, content, person) -> str        the DM's words, by item id: "hand-mirror (1 left), pie" ("": none)
"""

from game.content.model import Content, Person
from game.state.model import Game


def _key(person: Person, item: str) -> str:
    return f"{person.id}:{item}"


def left(game: Game, person: Person, item: str) -> int | None:
    count = person.stock_counts.get(item)
    if count is None:
        return None
    return max(0, int(count) - game.handed.get(_key(person, item), 0))


def in_stock(game: Game, content: Content, person: Person) -> list[str]:
    return [item for item in person.stock if item in content.items and left(game, person, item) != 0]


def hand_out(game: Game, person: Person, item: str) -> str | None:
    now = left(game, person, item)
    if now is None:
        return None
    if now == 0:
        return f"{person.name} has no {item} left to give: the only one is given already."
    game.handed[_key(person, item)] = game.handed.get(_key(person, item), 0) + 1
    return None


def offered(game: Game, content: Content, person: Person) -> str:
    words = []
    for item in (thing for thing in person.stock if thing in content.items):
        now = left(game, person, item)
        words.append(item if now is None else f"{item} ({now} left)" if now else f"{item} (none left)")
    return ", ".join(words)
