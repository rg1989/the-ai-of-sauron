"""Setup (docs/integration.md section 6): a lobby game made from the content, and the heroes put in at Begin.

    new_game(content, game_id, mode) -> Game   the lobby: every placed person in their own zone, no seats yet
    menu_game(difficulty, v, seq, host) -> Game  no game chosen (docs/SPEC.md section 5b): no world, act or figures
    at_start(saved, content) -> Game       the game a server starts with: a saved game in play goes on; anything
                                           else (no save, a saved lobby or menu) is the menu at the saved level
    begin(game, content)                   one hero Figure per seat on the start zone's hero spawns, each with a copy
                                           of its sheet in Game.sheets (docs/heroes.md section 1); phase "play"
    lobby_heroes(game, content, names)     the lobby snapshot's "ready" list: [{id, name, species, class, taken_by}]

The zones open at the start are the built zones whose `opens` is "start". The quests that are not hidden are open.
A server with no save starts at the difficulty "story" (docs/SPEC.md section 5a); a saved lobby or menu keeps its
level (and its v and seq, so an open screen takes the menu, LESSONS R24); New game keeps the table's level
(game/table/choosing.py). A saved lobby keeps nothing else: nothing has happened in it (LESSONS R39).
"""

import copy

from game.content.model import Content
from game.rules.difficulty import NEW_GAME
from game.rules.sheets import fill
from game.rules.walk import free_spots
from game.state.model import Game
from game.table.cast import figure_of_hero, figure_of_person


def start_zone(content: Content) -> str:
    """The act's start zone: the entry with "start", else the first built zone."""
    for entry in content.act.zones:
        if entry.get("start") and entry["zone"] in content.zones:
            return entry["zone"]
    return next(iter(content.zones))


def open_at_start(content: Content) -> list[str]:
    return [e["zone"] for e in content.act.zones if e.get("opens") == "start" and e["zone"] in content.zones]


def new_game(content: Content, game_id: str, mode: str = "multiplayer") -> Game:
    """A fresh lobby game of the content's world and first act, solo or multiplayer."""
    figures = {person.id: figure_of_person(person) for person in content.act.people.values()}
    companion = content.act.companion
    if companion in figures:
        figures[companion].follows = "party"
    return Game(
        id=game_id,
        world=content.world.get("id", ""),
        act=content.act.id,
        zone=start_zone(content),
        phase="lobby",
        zones_open=open_at_start(content),
        figures=figures,
        quests={q["id"]: "open" for q in content.act.quests if not q.get("hidden")},
        difficulty=NEW_GAME,
        mode=mode,
    )


def menu_game(difficulty: str = NEW_GAME, v: int = 0, seq: int = 0, host: str | None = None) -> Game:
    return Game(id="", world="", act="", zone="", phase="menu", v=v, seq=seq, host=host, difficulty=difficulty)


def at_start(saved: Game | None, content: Content | None = None) -> Game:
    """A game in play is a snapshot and goes on as it was (with the content: an old save takes its sheets from it,
    and the heroes' numbers are derived again, game/rules/sheets.py fill). A saved lobby or menu is the menu at its
    level."""
    if saved is None:
        return menu_game()
    if saved.phase == "play":
        if content is not None:
            fill(saved, content)
        return saved
    return menu_game(saved.difficulty, saved.v, saved.seq, saved.host)


def begin(game: Game, content: Content) -> None:
    """Each seat's hero stands on a hero spawn of the start zone, in seat order (more seats than spawns: on the
    free square nearest the last spawn); the story begins. A start zone with no hero spawn is a content error."""
    zone = content.zones[game.zone]
    spawns = [tuple(cell) for cell in zone.spawns]
    if not spawns:
        raise ValueError(f"the start zone {zone.id} has no hero spawn")
    for n, seat in enumerate(sorted(game.seats, key=lambda s: s.id)):
        cell = spawns[n] if n < len(spawns) else free_spots(game, zone, spawns[-1])[0]
        game.sheets[seat.hero] = copy.deepcopy(content.heroes[seat.hero])
        if seat.hero_name:
            game.sheets[seat.hero]["name"] = seat.hero_name  # a character of its own (owner, 2026-11-22)
        game.figures[seat.hero] = figure_of_hero(game.sheets[seat.hero], seat.id, zone.id, cell, content)
    game.phase = "play"


def lobby_heroes(game: Game, content: Content, names: dict[str, str]) -> list[dict]:
    """Every ready hero for the lobby cards; `taken_by` is the name of the player who took it (None: free).
    `names` maps a player id to the name the table knows."""
    taken = {seat.hero: seat for seat in game.seats}
    out = []
    for hero_id in content.act.ready_heroes:
        sheet = content.heroes.get(hero_id, {})
        seat = taken.get(hero_id)
        taken_by = None
        if seat is not None:
            taken_by = seat.owner_name or names.get(seat.owner or "") or seat.owner
        out.append(
            {
                "id": hero_id,
                "name": (seat.hero_name if seat else "") or sheet.get("name", hero_id),
                "hero_name": seat.hero_name if seat else "",  # the player's own name for it (lobby hero_name)
                "species": sheet.get("race") or sheet.get("species", ""),  # the sheet's own race (half-elf)
                "class": sheet.get("class", ""),
                "taken_by": taken_by,
            }
        )
    return out
