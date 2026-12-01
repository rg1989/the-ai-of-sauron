"""The slice on two screens, from the title to the Underburrow (docs/integration.md section 8), against the running
server and the live brain. Each player acts on their own screen where a player would (the title's Multiplayer and
the story card, the lobby cards, Begin, a click on the ground, End turn, typing "I pass my turn", the attack bar and
a click on a foe, the well and its question); the rest goes over HTTP as that player. Every step is two screenshots
in recordings/wiring/<run>/ and report.md.

    tools/playthrough/server.sh <run>
    uv run python -m tools.playthrough.slice --run <run>
    tools/playthrough/server.sh <run> stop
"""

import argparse
import json
import time

from tools.playthrough import looks
from tools.playthrough.play import Play

MAX_HERO_TURNS = 24
SPEECH = ["line", "roll"]
STORY = "runaway-bestiary"


def take_hero(name: str) -> str:
    """Click Take on that hero's card (a card already mine says Yours and is left as it is)."""
    return f"""(() => {{
      const cards = [...document.querySelectorAll('.hero-card')];
      const card = cards.find((c) => c.querySelector('b').textContent === {json.dumps(name)});
      if (!card) return 'no card for {name}';
      if (card.classList.contains('mine')) return 'already mine';
      const button = [...card.querySelectorAll('button')].find((b) => b.textContent !== 'Leave');
      if (!button) return 'taken';
      button.click();
      return button.textContent;
    }})()"""


def press(selector: str) -> str:
    """Click a button of the page when it is there and shown."""
    return f"""(() => {{
      const b = document.querySelector({json.dumps(selector)});
      if (!b || b.hidden || b.closest('[hidden]')) return 'no {selector}';
      b.click();
      return b.textContent;
    }})()"""


def press_text(text: str) -> str:
    """Click the first shown button whose words begin with `text` (the menu's words, docs/SPEC.md section 5b)."""
    return f"""(() => {{
      const shown = (el) => !el.hidden && !el.closest('[hidden]') && el.getClientRects().length > 0;
      const all = [...document.querySelectorAll('button, a, [role=button]')].filter(shown);
      const hit = all.find((el) => el.textContent.trim().startsWith({json.dumps(text)}));
      if (!hit) return 'no {text}';
      hit.click();
      return hit.textContent.trim();
    }})()"""


BEGIN = press("#begin")
END_TURN = press("#turnbar .end")


def typed(text: str) -> str:
    return f"""(() => {{
      const draft = document.getElementById('draft');
      draft.value = {json.dumps(text)};
      draft.dispatchEvent(new Event('input'));
      document.getElementById('composer').requestSubmit();
      return 'sent';
    }})()"""


def attack_with(attack: str, target: str) -> str:
    """Its tile on the action panel (docs/action-panel.md), chosen unless it already is (a click on the chosen tile
    lets go of it: section 5.1), then a click on the foe. A missing tile is an error: a run that clicked nothing once
    passed a whole fight with no attack made."""
    return f"""(() => {{
      const tile = document.querySelector('#turnbar .tile[data-id={json.dumps(attack)}]');
      if (!tile) throw new Error('no {attack} tile on the action panel');
      if (!tile.classList.contains('chosen')) tile.click();
      const chosen = document.querySelector('#turnbar .tile.chosen');
      const at = dm.clickFigure({json.dumps(target)});
      return {{chosen: chosen && chosen.dataset.id, at}};
    }})()"""


def multiplayer_game(play: Play) -> None:
    """The host makes a multiplayer game of the Runaway Bestiary on his screen: the title's Multiplayer, then the
    story card's Play this story. When his page has no such buttons (or the game did not come), over HTTP."""
    play.screen("the host chooses Multiplayer on the title", "host", press_text("Multiplayer"))
    play.screen("the host plays the Runaway Bestiary", "host", press_text("Play this story"))
    state = play.state()
    if state["phase"] != "lobby" or state.get("mode") != "multiplayer":
        play.notes.append(f"The title did not make a multiplayer lobby (phase {state['phase']}): made over HTTP.")
        play.step("the host makes a multiplayer game (over HTTP)", "host", "new", STORY, "multiplayer")


def lobby(play: Play) -> None:
    multiplayer_game(play)
    play.screen("the host takes Roman on his screen", "host", take_hero("Roman"))
    play.screen("the guest takes Nina on her screen", "guest", take_hero("Nina"))
    play.screen("the host begins", "host", BEGIN, hold=SPEECH)


def walk_on_screen(play: Play, what: str, who: str, cell: list[int]) -> None:
    """A click on that square; when it is off the screen the player first pans the camera there (as a drag does)."""
    if not play.eval(who, f"dm.onScreen({json.dumps(cell)})"):
        play.eval(who, f"dm.pan({json.dumps(cell)})")
        time.sleep(1.0)  # a few frames, so the camera stands at its new place
    seen = play.eval(who, f"dm.pick({json.dumps(cell)})")
    if not isinstance(seen, dict) or seen.get("kind") != "ground" or seen.get("cell") != cell:
        kind = seen.get("kind") if isinstance(seen, dict) else "nothing"
        play.notes.append(f"{what}: {cell} is hidden behind {kind} on the screen, so the walk went over HTTP.")
        play.step(f"{what} (over HTTP)", who, "walk", cell)
        return
    play.screen(what, who, f"dm.click({json.dumps(cell)})")


def walks(play: Play) -> None:
    looks.hover(play, "professor", "host", figure="professor")
    looks.hover(play, "lectern", "host", cell=[6, 9], h=0.9)
    looks.hover(play, "tower-door", "host", cell=[8, 14], h=1.0)
    looks.keys(play, "guest")
    walk_on_screen(play, "Roman walks to the tower door (a click)", "host", [8, 14])
    walk_on_screen(play, "Roman walks out of the tower (a click)", "host", [10, 17])
    walk_on_screen(play, "Nina walks to Well Lane (a click)", "guest", [11, 19])
    looks.hidden(play, "host", "professor")
    if play.state()["fight"] is None:
        play.notes.append("The pie thieves did not notice Nina: Roman walks closer.")
        walk_on_screen(play, "Roman walks closer (a click)", "host", [10, 20])


def seat_of(play: Play, hero: str) -> str:
    seat = next(s for s in play.state()["seats"] if s["hero"] == hero)
    return "host" if seat["owner"] == "host" else "guest"


def mine(play: Play, hero: str) -> bool:
    battle = play.state()["fight"]
    return battle is not None and battle["current"] == hero


def fight(play: Play) -> None:
    """The wrong seat, a talk then End turn, a typed pass, then attacks from the attack bar until it ends."""
    tried: set[str] = set()
    for _ in range(MAX_HERO_TURNS):
        battle = play.state()["fight"]
        if battle is None:
            return
        hero = battle["current"]
        who = seat_of(play, hero)
        other = "guest" if who == "host" else "host"
        name = hero.title()
        if "wrong" not in tried:
            tried.add("wrong")
            play.step(f"the other seat tries to act on {name}'s turn", other, "say", "I grab a pie!")
            play.shot("turn-bar-both-screens")
        if "end" not in tried:
            tried.add("end")
            play.screen(f"{name} presses End turn before acting", who, END_TURN, hold=SPEECH)
            continue
        if "pass" not in tried:
            tried.add("pass")
            play.screen(f"{name} types I pass my turn", who, typed("I pass my turn"), hold=SPEECH)
            continue
        strike(play, who, hero)
    play.notes.append("The fight did not end within the turns allowed.")


def strike(play: Play, who: str, hero: str) -> None:
    figures = {f["id"]: f for f in play.state()["figures"]}
    target = "nib" if "nib" in figures else "gorp"
    if not any("hover attack" in note for note in play.notes):
        looks.hover(play, "attack", who, figure=target)
    attacks = figures[hero].get("attacks", [])
    hurt = figures[target]["hp"] < figures[target]["max_hp"]
    chosen = choose(attacks, hurt)
    play.screen(f"{hero.title()} attacks {target.title()} with {chosen}", who, attack_with(chosen, target), hold=SPEECH)
    if mine(play, hero):
        play.screen(f"{hero.title()} ends the turn", who, END_TURN)


def choose(attacks: list[dict], finish: bool) -> str:
    """To finish a hurt foe a spell that always hits while it has uses; else a spell attack; else the first."""
    for attack in attacks:
        if finish and attack.get("roll") == "auto" and attack.get("left"):
            return attack["id"]
    for attack in attacks:
        if attack.get("kind") == "spell" and attack.get("roll") == "attack":
            return attack["id"]
    return attacks[0]["id"]


def pies(play: Play) -> None:
    """After the fight: point at a pie on the ground, then click it (the server walks Roman up to it)."""
    lying = [g for g in play.state()["ground"] if g["item"] == "pie"]
    if not lying:
        play.notes.append("No pie lay on the ground after the fight.")
        return
    cell = lying[0]["cell"]
    if not play.eval("host", f"dm.onScreen({json.dumps(cell)})"):
        play.eval("host", f"dm.pan({json.dumps(cell)})")
        time.sleep(1.0)
    looks.hover(play, "pie", "host", cell=cell, h=0.05)
    play.screen("Roman clicks the pie on the ground", "host", f"dm.click({json.dumps(cell)})")


def the_well(play: Play) -> None:
    for cell in ([9, 22], [10, 22], [8, 22], [10, 23]):
        walk_on_screen(play, f"Roman walks to the old well {cell}", "host", cell)
        if play.state()["figures"] and _at(play, "roman", cell):
            break
    covered(play)
    for who in ("host", "guest"):
        play.eval(who, "dm.look(dm.latest().figures.find((f) => f.id === 'roman').cell, 0, 55)")
    looks.hover(play, "well", "host", cell=[9, 25], h=0.6)
    play.screen("Roman clicks the old well", "host", "dm.click([9, 25])")
    play.shot("the-question")
    play.screen("Roman says Go: the whole party goes down", "host", "dm.answer(true)", hold=SPEECH)
    play.step("Nina talks to the toll kobolds", "guest", "say", "Hello! How much to cross your bridge?", hold=SPEECH)


def _at(play: Play, fid: str, cell: list[int]) -> bool:
    return any(f["id"] == fid and f["cell"] == cell for f in play.state()["figures"])


def covered(play: Play) -> None:
    """The camera turned low behind the old well (the hero stands north of it), then a quarter turn: the scenery
    stays solid and the hero shows through it as its own model. Both screens turn the same way."""
    cell = next(f["cell"] for f in play.state()["figures"] if f["id"] == "roman")
    for yaw, tilt in ((0, 26), (30, 30)):
        for who in ("host", "guest"):
            play.eval(who, f"dm.look({json.dumps(cell)}, {yaw}, {tilt})")
        time.sleep(5)  # the far screens draw a few frames at their new angle before the shot
        play.shot(f"covered-yaw{yaw}-tilt{tilt}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tools.playthrough.slice")
    parser.add_argument("--run", default=time.strftime("slice-%H%M%S"))
    args = parser.parse_args(argv)
    play = Play(args.run)
    try:
        play.open()
        lobby(play)
        walks(play)
        fight(play)
        pies(play)
        the_well(play)
    except Exception as err:  # noqa: BLE001 - the report is written whatever stopped the play
        play.notes.append(f"The play stopped: {err!r}")
        raise
    finally:
        print(f"report: {play.write()}")
        play.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
