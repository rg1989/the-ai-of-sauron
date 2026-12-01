"""Play the first slice on a running server with two seats over HTTP and SSE, against the real brain.

    uv run python -m tools.playthrough.slice_bot --port 8805 [--out recordings/playthrough]

It starts nothing itself: the server must run (VOICE=off, its own saves folder). The host (Roman) makes a
multiplayer game of the Runaway Bestiary (from the menu, or over the game there); he and a guest (Nina) take their
heroes and begin; they walk out of the tower to Well Lane; in the fight they try the
wrong seat, talk, End turn, "I pass my turn", and attack until it ends; then ask for a guide, walk to the old well
and go down. Every beat is printed on one line; after every step the checks of docs/integration.md section 8 run;
the report goes to <out>/<time>/report.md (each step: what was sent, the answer, the seconds, the lines, the checks).
"""

import argparse
import json
import time
from pathlib import Path

from tools.playthrough import checks
from tools.playthrough.bot import Bot
from tools.playthrough.break_it import guide_note

STEP_TIMEOUT = 240.0
MAX_HERO_TURNS = 30
REPO = Path(__file__).resolve().parents[2]


class Run:
    def __init__(self, port: int, pace: bool = False):
        self.host = Bot(port, on_beat=self._print, pace=pace)
        self.guest = Bot(port, guest=True, client="guest-1", pace=pace)
        self.bots = {"host": self.host, "guest": self.guest}
        self.steps: list[dict] = []
        self.notes: list[str] = []

    def _print(self, bot, beat: dict) -> None:
        text = checks.one_line(beat)
        if text:
            print(text, flush=True)

    def last_seq(self) -> int:
        return self.host.beats[-1]["seq"] if self.host.beats else 0

    def step(self, what: str, who: str, action: str, *args) -> tuple[int, dict]:
        bot = self.bots[who]
        before = self.last_seq()
        print(f"--- {what}", flush=True)
        started = time.monotonic()
        status, body = getattr(bot, action)(*args)
        opened = bot.wait_floor_open(STEP_TIMEOUT, after_v=body.get("v", 0))
        seconds = time.monotonic() - started
        time.sleep(0.6)  # the streams catch up with the last beats
        problems = checks.all_checks(self.host.beats, self.guest.beats)
        new = self.host.beats_since(before)
        self.steps.append(
            {
                "what": what,
                "who": who,
                "sent": f"{action} {args}",
                "status": status,
                "body": body,
                "seconds": round(seconds, 1),
                "opened": opened,
                "beats": new,
                "problems": problems,
            }
        )
        if status != 200:
            print(f"    refused {status}: {body.get('error')}", flush=True)
        return status, body

    def state(self) -> dict:
        return self.host.get_state()

    def seat_bot(self, hero: str) -> str:
        seat = next(s for s in self.state()["seats"] if s["hero"] == hero)
        return "host" if seat["owner"] == "host" else "guest"


def play(run: Run) -> None:
    run.host.start()
    run.guest.start()
    run.step("the host makes a multiplayer game", "host", "new", "runaway-bestiary", "multiplayer")
    run.step("the host names himself", "host", "name", "Roman")
    run.step("the guest names herself", "guest", "name", "Nina")
    run.step("the host takes Roman", "host", "claim", "roman")
    run.step("the guest takes Nina", "guest", "claim", "nina")
    run.step("the host begins", "host", "begin")
    run.step("Roman walks to the tower door", "host", "walk", [8, 14])
    run.step("Roman walks out of the tower", "host", "walk", [10, 17])
    run.step("Nina walks to Well Lane", "guest", "walk", [11, 19])
    if run.state()["fight"] is None:
        run.notes.append("The pie thieves did not notice Nina: Roman walks closer.")
        run.step("Roman walks closer", "host", "walk", [10, 19])
    fight(run)
    run.step("Roman asks for a guide", "host", "say", "Is there anyone around who could guide us down the old well?")
    run.step("Nina hires whoever came", "guest", "say", "You there! Will you join us as our guide, for a pie?")
    for cell in ([9, 23], [10, 23], [8, 23], [9, 22]):
        status, _ = run.step(f"Roman walks to the old well {cell}", "host", "walk", cell)
        if status == 200:
            break
    run.step("Roman leads the party down the well", "host", "travel", [9, 25])
    run.notes.append(guide_note(run.state()))
    run.step("Nina talks to the toll kobolds", "guest", "say", "Hello! How much to cross your bridge?")


def fight(run: Run) -> None:
    """The first hero turn talks and ends with End turn, the second passes, the rest attack until it ends."""
    tried = set()
    for _ in range(MAX_HERO_TURNS):
        state = run.state()
        battle = state["fight"]
        if battle is None:
            return
        hero = battle["current"]
        who = run.seat_bot(hero)
        other = "guest" if who == "host" else "host"
        name = hero.title()
        if "wrong seat" not in tried:
            tried.add("wrong seat")
            run.step(f"the other seat tries to act on {name}'s turn", other, "say", "I grab a pie!")
        if "talk" not in tried:
            tried.add("talk")
            run.step(f"{name} talks on their turn", who, "say", "Oi! Drop those pies, you little thieves!")
            run.notes.append(_still_mine(run, hero, "after a talk"))
            if _mine(run, hero):
                run.step(f"{name} ends the turn", who, "end_turn")
            continue
        if "pass" not in tried:
            tried.add("pass")
            run.step(f"{name} passes", who, "say", "I pass my turn")
            continue
        _attack(run, who, hero)
    run.notes.append("The fight did not end within the turns allowed.")


def _attack(run: Run, who: str, hero: str) -> None:
    figures = {f["id"]: f for f in run.state()["figures"]}
    target = "nib" if "nib" in figures else "gorp"
    hurt = figures[target]["hp"] < figures[target]["max_hp"]
    chosen = best_attack(figures[hero].get("attacks", []), finish=hurt)
    status, _ = run.step(f"{hero.title()} attacks {target.title()} ({chosen})", who, "attack", target, chosen)
    if status == 200 and _mine(run, hero):
        run.step(f"{hero.title()} ends the turn", who, "end_turn")
    elif status != 200 and _mine(run, hero):
        run.step(f"{hero.title()} ends the turn (the attack was refused)", who, "end_turn")


def best_attack(attacks: list[dict], finish: bool = True) -> str | None:
    """To finish a hurt foe, a spell that always hits while it has uses left; else a spell attack (a hit that may
    leave the foe standing, so its pie drops first); else the hero's first attack."""
    for attack in attacks:
        if finish and attack.get("roll") == "auto" and attack.get("left"):
            return attack["id"]
    for attack in attacks:
        if attack.get("kind") == "spell" and attack.get("roll") == "attack":
            return attack["id"]
    return None


def _mine(run: Run, hero: str) -> bool:
    battle = run.state()["fight"]
    return battle is not None and battle["current"] == hero


def _still_mine(run: Run, hero: str, when: str) -> str:
    battle = run.state()["fight"]
    mine = battle is not None and battle["current"] == hero
    used = battle["action_used"] if mine else None
    return f"{hero.title()}'s turn {when}: {'still theirs' if mine else 'over'} (action used: {used})."


def write_report(run: Run, out: Path) -> Path:
    from tools.playthrough.report import report_text

    folder = out / time.strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "report.md"
    path.write_text(report_text(run), encoding="utf-8")
    beats = "".join(json.dumps(b) + "\n" for b in run.host.beats)
    (folder / "beats.jsonl").write_text(beats, encoding="utf-8")
    return path


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tools.playthrough.slice_bot")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--out", default=str(REPO / "recordings" / "playthrough"))
    parser.add_argument("--pace", action="store_true", help="report each line heard after its ms, as a screen does")
    args = parser.parse_args(argv)
    run = Run(args.port, pace=args.pace)
    try:
        play(run)
    except Exception as err:  # noqa: BLE001 - the report is written whatever stopped the play
        run.notes.append(f"The play stopped: {err!r}")
    finally:
        run.host.stop()
        run.guest.stop()
    path = write_report(run, Path(args.out))
    print(f"report: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
