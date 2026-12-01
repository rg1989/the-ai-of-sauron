"""One step at a time through any act on the running game, as two players over the real HTTP and SSE (bot.py),
with two muted headless screens beside it when you want them. Made for the final play of The Invitation
(docs/notes/final-playthrough.md) and kept for the next campaign: nothing in it knows an act.

    tools/playthrough/server.sh <run>                                         (RUNS=recordings/final-play)
    uv run python -m tools.playthrough.act_drive <run> <command> [args]

Players are 1 (the host, Host: localhost) and 2 (the guest, guest.localhost, client guest-1). A square is "AO12"
or "40,11". Commands:

    new <campaign> <mode> <hero1> [hero2]     a game over HTTP (names, heroes); the lobby stays open
    begin | heat <level> | difficulty <level> | rest short|long
    say <p> "<text>" | walk <p> <sq> | go <p> <sq> | attack <p> <target> [attack] | travel <p> <sq> | end <p>
    steal <p> <target> | pickup <p> <item> | picks <p> (the first options of each level-up pick) | snap | wait
    eye start | eye go | eye stop | shot <label> | js <1|2> "<expression>" | music

Each command waits for the floor to open again and prints the beats it brought, short, and a snapshot summary.
Every step is one line of <run>/steps.jsonl (when, how long, what, the answer): the clock of the play and its
count of player turns. Beats go to <run>/beats.jsonl, the newest snapshot to <run>/last-state.json, shots to
<run>/NN-<label>-<host|guest>.png. CATCH="<words>" before a command shoots both screens the moment a calm note
with those words shows (a mishap's: tools/playthrough/catch_note.py).
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

from tools.playthrough import catch_note
from tools.playthrough.bot import Bot

REPO = Path(__file__).resolve().parents[2]
PORT = int(os.environ.get("PLAY_PORT", "8800"))
RUNS = REPO / os.environ.get("RUNS", "recordings/final-play")
EYES = {"1": int(os.environ.get("EYE_HOST", "9415")), "2": int(os.environ.get("EYE_GUEST", "9416"))}
PAGES = {
    "1": f"http://localhost:{PORT}/?mute=1&speed=6&name=Roman",
    "2": f"http://guest.localhost:{PORT}/?mute=1&speed=6&name=Nina&client=guest-1",
}
CONTINUE = """(() => { const b = [...document.querySelectorAll('button')]
  .find((b) => b.getClientRects().length && b.textContent.trim().startsWith('Continue'));
  if (b) b.click(); return Boolean(b); })()"""
SCREEN_COMMANDS = ("eye", "shot", "js", "music")
PLAYER_TURNS = {"say", "walk", "go", "attack", "travel", "end", "steal", "pickup"}
WAIT = 240.0
KEEP = ("who", "target", "item", "quest", "name", "id", "door", "zone", "level", "ok", "total", "against",
        "damage", "label", "title", "text", "exit", "to", "how", "with", "step", "heat", "card")  # fmt: skip


def square(text: str) -> list[int]:
    """'AO12' -> [40, 11]; '40,11' -> [40, 11]."""
    if "," in text:
        return [int(part) for part in text.split(",")]
    letters = "".join(c for c in text if c.isalpha()).upper()
    column = 0
    for c in letters:
        column = column * 26 + (ord(c) - 64)
    return [column - 1, int(text[len(letters) :]) - 1]


def name_of(cell) -> str:
    x, y = cell
    letters = ""
    x += 1
    while x:
        x, rest = divmod(x - 1, 26)
        letters = chr(65 + rest) + letters
    return f"{letters}{y + 1}"


def short(beat: dict) -> str:
    if beat.get("kind") == "line":
        return f"[{beat['seq']}] {beat.get('by')}: {beat.get('text')}"
    what = beat.get("what") or beat.get("cue") or ""
    keep = {k: beat[k] for k in KEEP if k in beat}
    return f"[{beat['seq']}] {beat.get('kind')}:{what} {json.dumps(keep, ensure_ascii=False)[:300]}"


def snap(state: dict) -> str:
    out = [f"v {state.get('v')} zone {state.get('zone')} phase {state.get('phase')} floor {state.get('floor')}"]
    fight = state.get("fight")
    if fight:
        out.append(f"FIGHT round {fight.get('round')} current {fight.get('current')} order {fight.get('order')}")
    for fig in state.get("figures", []):
        holds = [(k, v.get("item")) for k, v in (fig.get("holds") or {}).items()]
        pack = sorted({p.get("item") for p in (fig.get("pack") or [])})
        out.append(
            f"  {fig['id']:12} {fig.get('side'):7} {name_of(fig['cell']):5} hp {fig.get('hp')}/{fig.get('max_hp')}"
            f" lvl {fig.get('level', '')} holds {holds} pack {pack}"
        )
    out.append(f"quests {[(q['id'], q['state']) for q in state.get('quests', [])]}")
    mature = state.get("mature") or {}
    if mature:
        out.append(f"mature heat {mature.get('heat')} bonds {mature.get('bonds')} interlude {mature.get('interlude')}")
    return "\n".join(out)


def eye(*args: str, timeout: float = 90.0) -> str:
    done = subprocess.run(
        ["node", str(REPO / "tools" / "eye.mjs"), *args], capture_output=True, text=True, timeout=timeout
    )
    return (done.stdout + done.stderr).strip()


def screens_up() -> dict[str, bool]:
    out = {}
    for who, port in EYES.items():
        out[who] = "No headless screen" not in eye("eval", "1", str(port), timeout=30)
    return out


def wake(who: str) -> None:
    """A screen that closed itself (idle) is started again on its page, and waited for until its board is up."""
    port = str(EYES[who])
    if "No headless screen" not in eye("eval", "1", port, timeout=30):
        return
    print(eye("start", port))
    print(eye("go", PAGES[who], port))
    time.sleep(4)
    print(eye("eval", CONTINUE, port))  # the host's page opens on the title over a game in play, which pauses it
    for _ in range(60):
        if eye("eval", "Boolean(window.dm && dm.latest() && dm.idle())", port, timeout=30) == "true":
            return
        time.sleep(2)


def shot(run: Path, label: str) -> list[str]:
    count = len(list(run.glob("[0-9][0-9]-*-host.png"))) + 1
    names = []
    for who, side in (("1", "host"), ("2", "guest")):
        wake(who)
        name = f"{count:02d}-{label}-{side}.png"
        print(eye("shot", str(run / name), str(EYES[who]), "1440", "900"))
        names.append(name)
    return names


def screen_command(run: Path, cmd: str, args: list[str]) -> None:
    if cmd == "eye":
        for who, port in EYES.items():
            if args[0] == "start":
                print(eye("start", str(port)))
            if args[0] in ("start", "go"):
                print(eye("go", PAGES[who], str(port)))
            if args[0] == "stop":
                print(eye("stop", str(port)))
    elif cmd == "shot":
        print(shot(run, args[0]))
    elif cmd == "js":
        wake(args[0])
        print(eye("eval", args[1], str(EYES[args[0]])))
    elif cmd == "music":
        for who, port in EYES.items():
            wake(who)
            print(who, eye("eval", "JSON.stringify(dm.music())", str(port)))


def new_game(bots: dict, args: list[str]):
    host, guest = bots["1"], bots["2"]
    answer = host.new(args[0], args[1])
    time.sleep(1)
    host.name("Roman-player")
    guest.name("Nina-player")
    host.claim(args[2])
    if len(args) > 3:
        guest.claim(args[3])
    return answer


TABLE_COMMANDS = {  # commands of the table: (bots, args)
    "new": new_game,
    "begin": lambda bots, args: bots["1"].begin(),
    "heat": lambda bots, args: bots["1"].post("heat", {"level": args[0]}),
    "difficulty": lambda bots, args: bots["1"].post("difficulty", {"level": args[0]}),
    "rest": lambda bots, args: bots["1"].post("rest", {"kind": args[0]}),
}
PLAYER_COMMANDS = {  # commands of one player: (that player's bot, args after the player)
    "say": lambda bot, rest: bot.say(rest[0]),
    "walk": lambda bot, rest: bot.walk(square(rest[0])),
    "go": lambda bot, rest: go(bot, square(rest[0])),
    "attack": lambda bot, rest: bot.attack(rest[0], rest[1] if len(rest) > 1 else None),
    "travel": lambda bot, rest: bot.travel(square(rest[0])),
    "end": lambda bot, rest: bot.end_turn(),
    "steal": lambda bot, rest: bot.post("steal", {"seat": bot.seat(), "target": rest[0]}),
    "pickup": lambda bot, rest: bot.post("pick_up", {"seat": bot.seat(), "item": rest[0]}),
    "picks": lambda bot, rest: picks(bot),
}


def act(bots: dict, cmd: str, args: list[str]):
    """One command from the tables; an unknown one (snap, wait) does nothing."""
    if cmd in TABLE_COMMANDS:
        return TABLE_COMMANDS[cmd](bots, args)
    if cmd in PLAYER_COMMANDS:
        return PLAYER_COMMANDS[cmd](bots[args[0]], args[1:])
    return None


def picks(bot: Bot):
    """The hero's waiting level-up picks, each answered with its first options (a player who chose them)."""
    seat = bot.seat()
    hero = next(s["hero"] for s in bot.get_state()["seats"] if s["id"] == seat)
    figure = next(f for f in bot.get_state()["figures"] if f["id"] == hero)
    pending = (figure.get("sheet") or {}).get("pending")
    if not pending:
        return 200, {"note": "nothing to choose"}
    answers = {}
    for pick in pending["picks"]:
        if isinstance(pick.get("points"), int):
            first = pick["options"][0]["id"]
            answers[pick["id"]] = {first: pick["points"]}
        else:
            answers[pick["id"]] = [o["id"] for o in pick["options"][: pick.get("count", 1)]]
    return bot.post("level", {"seat": seat, "picks": answers})


def go(bot: Bot, goal: list[int]):
    """Toward a far square in walks the server takes (only a seen square can be walked to); stops at a fight."""
    answer = None
    seat = bot.seat()
    for _ in range(12):
        me = next(f for f in bot.get_state()["figures"] if f.get("seat") == seat)
        here = me["cell"]
        if here == goal:
            break
        moved = False
        for k in range(20, 0, -1):
            step = [round(here[0] + (goal[0] - here[0]) * k / 20), round(here[1] + (goal[1] - here[1]) * k / 20)]
            if step == here:
                continue
            answer = bot.walk(step)
            if answer[0] == 200:
                bot.wait_floor_open(timeout=WAIT, after_v=answer[1].get("v", 0))
                time.sleep(1.0)
                now = next(f for f in bot.get_state()["figures"] if f.get("seat") == seat)["cell"]
                moved = now != here  # a walk to a square with no seen path is taken and goes nowhere
                if moved:
                    break
        if not moved:
            print(f"go: stuck at {name_of(here)}: {answer}")
            break
        if bot.get_state().get("fight"):
            break
    return answer


def main(argv: list[str]) -> int:
    run = RUNS / argv[0]
    run.mkdir(parents=True, exist_ok=True)
    cmd, args = argv[1], argv[2:]
    if cmd in SCREEN_COMMANDS:
        screen_command(run, cmd, args)
        return 0
    bots = {"1": Bot(PORT).start(), "2": Bot(PORT, guest=True, client="guest-1").start()}
    host = bots["1"]
    seq0 = max([b["seq"] for b in host.beats] + [0])
    v0 = host.get_state().get("v", 0)
    started = time.time()
    words = os.environ.get("CATCH", "")  # a calm note to shoot while it shows (catch_note.py)
    catcher = catch_note.watch(words, eye, EYES["2"], lambda: print(shot(run, "note-" + words.replace(" ", "-"))))
    answer = act(bots, cmd, args)
    print("answer:", answer)
    if cmd not in ("snap", "heat", "difficulty"):
        after = answer[1].get("v", v0) if isinstance(answer, tuple) and isinstance(answer[1], dict) else v0
        host.wait_floor_open(timeout=WAIT, after_v=after)
        time.sleep(1.5)
    if catcher is not None:
        catcher.finish()
    seconds = round(time.time() - started, 1)
    beats = [b for b in host.beats_since(seq0) if b.get("kind") != "hello"]
    with open(run / "beats.jsonl", "a", encoding="utf-8") as out:
        for beat in beats:
            out.write(json.dumps({k: v for k, v in beat.items() if k != "state"}, ensure_ascii=False) + "\n")
    for beat in beats:
        print(short(beat))
    state = host.get_state()
    (run / "last-state.json").write_text(json.dumps(state, indent=1), encoding="utf-8")
    print(snap(state))
    status, body = answer if isinstance(answer, tuple) else (None, {})
    step = {"at": time.strftime("%H:%M:%S", time.localtime(started)), "seconds": seconds, "cmd": cmd, "args": args,
            "turn": cmd in PLAYER_TURNS, "status": status, "error": (body or {}).get("error"),
            "beats": [beats[0]["seq"], beats[-1]["seq"]] if beats else None, "v": state.get("v")}  # fmt: skip
    with open(run / "steps.jsonl", "a", encoding="utf-8") as out:
        out.write(json.dumps(step, ensure_ascii=False) + "\n")
    for bot in bots.values():
        bot.stop()
    for port in EYES.values():  # a screen that is up is used by this step, so its idle clock starts again
        eye("eval", "1", str(port), timeout=30)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
