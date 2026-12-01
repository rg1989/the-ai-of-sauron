"""Who is at the table, for every snapshot ("At the table" in the lobby, the watchers in play).

    players_of(game, names, online) -> [{id, name, online, host, watching}]
      names: player id -> the name they gave ("" when none); online: the ids of the players whose screens are open

Every player seen is listed, online or away. `watching`: the player owns no seat (a spectator). A player who gave no
name has an empty name (the screen says "someone"), never their client id.
"""


def players_of(game, names: dict[str, str], online: set) -> list[dict]:
    owners = {seat.owner for seat in game.seats}
    return [
        {"id": who, "name": name, "online": who in online, "host": who == game.host, "watching": who not in owners}
        for who, name in names.items()
    ]
