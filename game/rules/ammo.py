"""Ammunition (SRD 5.2.1, the Ammunition property): a bow needs its ammunition (the weapon's stats `ammo`: "arrow")
carried in the pack or a hand; each attack with it spends one piece; after a fight the hero finds half of what it
shot (round down) and it goes back into the pack.

    ammo_of(content, item_id) -> the ammunition item id the weapon needs, or None
    has_ammo(holds, pack, content, item_id) -> bool       the weapon needs none, or one piece is carried
    missing(fig, content, item_id) -> words | None        "Krug Fernhollow has no arrows left for the longbow."
    spend(game, content, fig, attack)                     one piece of a hero's out of the pack (else a hand);
                                                          Fight.shot counts it
    recover(game) -> [words]                              at the fight's end: half of each hero's shots come back
"""

from game.content.model import Content
from game.state.model import Attack, Figure, Game, Held


def ammo_of(content: Content, item_id: str) -> str | None:
    return ((content.items.get(item_id) or {}).get("stats") or {}).get("ammo")


def has_ammo(holds: dict, pack: list, content: Content, item_id: str) -> bool:
    need = ammo_of(content, item_id)
    return need is None or any(h.item == need for h in [*holds.values(), *pack])


def _plural(content: Content, ammo: str) -> str:
    words = (content.items.get(ammo) or {}).get("words") or []
    return words[1] if len(words) > 1 else f"{ammo}s"


def missing(fig: Figure, content: Content, item_id: str) -> str | None:
    if has_ammo(fig.holds, fig.pack, content, item_id):
        return None
    name = (content.items.get(item_id) or {}).get("name", item_id)
    return f"{fig.name} has no {_plural(content, ammo_of(content, item_id))} left for the {name}."


def spend(game: Game, content: Content, fig: Figure, attack: Attack) -> None:
    need = ammo_of(content, attack.id) if attack.kind != "spell" else None  # a bow's attack id is its item id
    if fig.side != "hero" or need is None:
        return
    piece = next((h for h in fig.pack if h.item == need), None)
    if piece is not None:
        fig.pack.remove(piece)
    else:
        hand = next((hand for hand, h in fig.holds.items() if h.item == need), None)
        if hand is None:
            return
        del fig.holds[hand]
    if game.fight is not None:
        game.fight.shot[fig.id] = game.fight.shot.get(fig.id, 0) + 1
    from game.rules import sheets  # sheets imports weapons, which imports this file

    sheets.refresh(game, content, fig)


def recover(game: Game, content: Content | None = None) -> list[str]:
    """Called before the fight is over (Game.fight still set)."""
    words = []
    for hero_id, shot in (game.fight.shot if game.fight else {}).items():
        fig = game.figures.get(hero_id)
        found = shot // 2
        if fig is None or found == 0:
            continue
        fig.pack += [Held("arrow") for _ in range(found)]
        if content is not None:
            from game.rules import sheets

            sheets.refresh(game, content, fig)
        words.append(f"{fig.name} finds {found} of the {shot} arrows shot.")
    return words
