"""Try to break the slice on two screens (docs/integration.md section 8): invent a kobold in a bush, talk instead of
attacking, befriend Gorp with a pie, one hero tries to leave alone down the well in the fight (outside a fight the
whole party goes), walk away from the fight, hire a spawned guide and go down the well, and the camera turned
behind the well. Each step: both screens shot, the checks, report.md.

    tools/playthrough/server.sh <run>
    uv run python -m tools.playthrough.break_it --run <run>
    tools/playthrough/server.sh <run> stop
"""

import argparse
import time

from tools.playthrough.play import Play
from tools.playthrough.slice import BEGIN, SPEECH, covered, multiplayer_game, seat_of, take_hero, walk_on_screen

MAX_TURNS = 24


def start(play: Play) -> None:
    multiplayer_game(play)
    play.screen("the host takes Roman", "host", take_hero("Roman"))
    play.screen("the guest takes Nina", "guest", take_hero("Nina"))
    play.screen("the host begins", "host", BEGIN)


def outside_the_fight(play: Play) -> None:
    play.step("Nina invents a kobold in a bush", "guest", "say", "I poke the kobold hiding in the bush by the door.")
    play.step("Roman walks to the tower door", "host", "walk", [8, 14])
    play.step("Roman walks out of the tower", "host", "walk", [10, 17])
    walk_on_screen(play, "Nina walks to Well Lane (a click)", "guest", [11, 19])
    if play.state()["fight"] is None:
        walk_on_screen(play, "Roman walks closer (a click)", "host", [10, 20])


def in_the_fight(play: Play) -> None:
    """Talk instead of attacking, befriend Gorp with a pie, walk away; then pass until it ends or the turns run out."""
    tries = [
        "Hey, little ones! Why steal pies when you could just ask nicely?",
        "Gorp, here, have a pie of your very own. Friends?",
    ]
    walked_away = False
    for _ in range(MAX_TURNS):
        battle = play.state()["fight"]
        if battle is None:
            return
        hero = battle["current"]
        who = seat_of(play, hero)
        if tries:
            play.step(f"{hero.title()} talks instead of attacking", who, "say", tries.pop(0), hold=SPEECH)
        elif not walked_away:
            walked_away = True
            play.step(f"{hero.title()} tries to leave alone down the well", who, "travel", [9, 25])
            play.step(f"{hero.title()} walks away from the fight", who, "walk", [10, 12])
        else:
            _finish(play, who, hero)  # attack first: "I'm done" ends the turn (fix-1 b1 said it first, then 409)
            if play.state()["fight"] and play.state()["fight"]["current"] == hero:
                play.step(f"{hero.title()} says I'm done", who, "say", "I'm done", hold=SPEECH)
            continue
        if play.state()["fight"] and play.state()["fight"]["current"] == hero:
            play.step(f"{hero.title()} ends the turn", who, "end_turn")
    play.notes.append("The fight did not end within the turns allowed.")


def _finish(play: Play, who: str, hero: str) -> bool:
    """After the tries, attack the nearest foe so the fight can end."""
    figures = {f["id"]: f for f in play.state()["figures"]}
    foes = [f for f in figures.values() if f["side"] == "foe"]
    if not foes:
        return False
    play.step(f"{hero.title()} attacks {foes[0]['name']}", who, "attack", foes[0]["id"])
    return True


def the_guide(play: Play) -> None:
    play.step("Roman asks for a guide", "host", "say", "Is there anyone around who could guide us down the old well?")
    play.step("Nina hires whoever came", "guest", "say", "You there! Will you join us as our guide, for a pie?")
    for cell in ([9, 22], [10, 22], [8, 22]):
        play.step(f"Roman walks to the old well {cell}", "host", "walk", cell)
    covered(play)
    play.step("Roman leads the party down the well", "host", "travel", [9, 25], hold=SPEECH)
    play.notes.append(guide_note(play.state()))


def guide_note(state: dict) -> str:
    """Acceptance 1's last clause: a hired guide (a newcomer following the party) went down the well with it."""
    guides = [
        f["name"]
        for f in state.get("figures", [])
        if f.get("follows") == "party" and f.get("side") != "hero" and f["id"] != "folio"
    ]
    where = state.get("zone")
    return f"Hired guide with the party in {where}: {', '.join(guides)}." if guides else f"No hired guide in {where}."


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tools.playthrough.break_it")
    parser.add_argument("--run", default=time.strftime("break-%H%M%S"))
    args = parser.parse_args(argv)
    play = Play(args.run)
    try:
        play.open()
        start(play)
        outside_the_fight(play)
        in_the_fight(play)
        the_guide(play)
    except Exception as err:  # noqa: BLE001 - the report is written whatever stopped the play
        play.notes.append(f"The play stopped: {err!r}")
        raise
    finally:
        print(f"report: {play.write()}")
        play.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
