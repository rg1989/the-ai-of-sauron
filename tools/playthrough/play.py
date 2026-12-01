"""Two screens and two seats on the running game (docs/integration.md section 8): the players' commands over HTTP
(bot.py's Bot), the screens' clicks through tools/eye.mjs, both screens shot at every step into
recordings/wiring/<run>/, the section 8 checks after each step, and report.md. It starts no server (server.sh); it
starts and stops the two headless screens. The bots never report beats heard: the screens do, so the floor opens
when both SCREENS have played a reply. Play(run): open(), step(what, who, action, *args), screen(what, who, js),
shot(label), eval(who, js), write(), close()."""

import json
import os
import subprocess
import time
import urllib.request
from pathlib import Path

from tools.playthrough import checks
from tools.playthrough.bot import Bot
from tools.playthrough.report import marks, promises

REPO = Path(__file__).resolve().parents[2]
PORT = int(os.environ.get("PLAY_PORT", "8800"))  # PLAY_PORT=8826: when 8800 holds another game
TOAST_WAIT = 1.0  # seconds after a click on a screen before its red toasts are read (a refusal's reason)
RED_TOASTS = "[...document.querySelectorAll('#toasts .toast:not(.calm)')].map((n) => n.textContent)"
EYES = {"host": 9395, "guest": 9396}
PAGES = {
    "host": f"http://localhost:{PORT}/?mute=1&speed=6&name=Roman",
    "guest": f"http://guest.localhost:{PORT}/?mute=1&speed=6&name=Nina&client=guest-1",
}
SIZE = ("1440", "900")
STEP_TIMEOUT = 300.0
HOLD_SHOTS = 6  # held lines and rolls shot per screen per step
LOOK = """(() => {
  const now = dm.now();
  const title = now && now.kind === 'cutscene' && !document.getElementById('titlecard').hidden ? now : null;
  return {held: dm.held(), title, fault: dm.fault()};
})()"""


class Seat(Bot):
    """A bot that sends the player's commands but never says a beat was heard: its screen does that."""

    def post(self, route: str, body: dict):
        if route == "heard":
            return 200, {}
        return super().post(route, body)


def eye(*args: str, timeout: float = 60.0) -> str:
    try:
        command = ["node", str(REPO / "tools" / "eye.mjs"), *args]
        done = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"eye {args[0]}: no answer in {timeout} s (the screen hangs)") from None
    if done.returncode != 0:
        raise RuntimeError(f"eye {args[0]}: {done.stderr.strip() or done.stdout.strip()}")
    return done.stdout.strip()


def up(port: int) -> bool:
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{port}/json/version", timeout=3)
        return True
    except OSError:
        return False


class Play:
    def __init__(self, run: str):
        self.dir = REPO / os.environ.get("RUNS", "recordings/wiring") / run
        self.dir.mkdir(parents=True, exist_ok=True)
        self.bots = {"host": Seat(PORT, on_beat=self._print), "guest": Seat(PORT, guest=True, client="guest-1")}
        self.steps: list[dict] = []
        self.notes: list[str] = []
        self.moments: dict[str, list[dict]] = {}
        self.count = 0

    def eval(self, who: str, js: str):
        """The value of a JavaScript expression on that screen (as JSON; an exception comes back as its text)."""
        out = eye("eval", f"JSON.stringify({{v: ({js})}})", str(EYES[who]))
        try:
            return json.loads(json.loads(out))["v"]
        except (json.JSONDecodeError, TypeError, KeyError):
            return out

    def open(self) -> None:
        for bot in self.bots.values():
            bot.start()
        for who in EYES:
            self.reopen(who)
            self._until(who, "Boolean(window.dm && window.dm.latest())", 120)

    def close(self) -> None:
        for bot in self.bots.values():
            bot.stop()
        for port in EYES.values():
            if up(port):
                try:
                    eye("stop", str(port), timeout=30)
                except RuntimeError:
                    pass

    def _until(self, who: str, js: str, timeout: float) -> bool:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                if self.eval(who, js) is True:
                    return True
            except RuntimeError as err:  # the screen closed itself (idle): start it again
                self.notes.append(f"{who} screen: {err}")
                self.reopen(who)
            time.sleep(0.5)
        return False

    def reopen(self, who: str) -> None:
        """Load the page again; a screen that is gone or hangs is started afresh first."""
        port = str(EYES[who])
        try:
            if up(EYES[who]):
                eye("go", PAGES[who], port)
                return
            eye("start", port)
        except RuntimeError:
            self.notes.append(f"step {self.count}: the {who} screen hung and was started again")
            try:
                eye("stop", port, timeout=20)
            finally:
                eye("start", port)
        eye("go", PAGES[who], port)

    def shot(self, label: str, who: str | None = None) -> list[str]:
        names = []
        for one in [who] if who else list(EYES):
            name = f"{self.count:02d}-{label}-{one}.png"
            for attempt in (1, 2):  # a busy far screen may fail once; then go on without that picture
                try:
                    eye("shot", str(self.dir / name), str(EYES[one]), *SIZE)
                    names.append(name)
                    break
                except RuntimeError as err:
                    time.sleep(3)
                    if attempt == 2:
                        self.notes.append(f"no shot {name}: {str(err)[-120:]}")
        return names

    def hold(self, kinds: list[str]) -> None:
        for who in EYES:
            self.eval(who, f"(dm.hold({json.dumps(kinds)}), dm.release())")

    def settle(self, after_v: int, held: list[str]) -> bool:
        """Until the floor is open at after_v or later and both screens have played every beat and stand still. A
        held line or roll on a screen is shot, then let go (at most HOLD_SHOTS a screen). A screen whose board could
        not start (a big file cut off on the way) is loaded again, and that is noted."""
        deadline = time.monotonic() + STEP_TIMEOUT
        shots = {who: 0 for who in EYES}
        host = self.bots["host"]
        while time.monotonic() < deadline:
            for who in EYES:
                self._look_in(who, shots, held)
            state = host.get_state()
            if state["floor"]["open"] and state.get("v", 0) >= after_v:
                target = host.beats[-1]["seq"] if host.beats else 0
                ask = f"dm.heard() >= {target} && dm.idle()"
                if all(self.eval(who, ask) is True for who in EYES):
                    return True
            time.sleep(0.4)
        return False

    def _look_in(self, who: str, shots: dict, held: list[str]) -> None:
        """One look at a screen while it plays: a fault mends it; a held line or roll, or a cutscene's title card,
        is shot (at most HOLD_SHOTS a screen a step), then let go."""
        try:
            seen = self.eval(who, LOOK)
        except RuntimeError as err:  # it hangs or closed itself
            seen = f"dm is not defined ({err})"
        broken = not isinstance(seen, dict) and "dm is not defined" in str(seen)  # its scripts did not all load
        if broken or isinstance(seen, dict) and seen.get("fault"):
            held.extend(self.shot("fault", who))
            why = "the page's scripts did not load" if broken else seen["fault"]
            self.notes.append(f"step {self.count}, {who} screen: {why} (the page was loaded again)")
            self.reopen(who)
            self._until(who, "Boolean(window.dm && window.dm.latest())", 120)
            return
        if not isinstance(seen, dict):
            return
        now = seen.get("held") or seen.get("title")
        taken = shots.setdefault(f"seqs-{who}", set())
        if now and now["seq"] not in taken and shots[who] < HOLD_SHOTS:
            taken.add(now["seq"])
            shots[who] += 1
            held.extend(self.shot(f"{now['kind']}{now['seq']}", who))
        if seen.get("held"):
            self.eval(who, "dm.release()" if shots[who] < HOLD_SHOTS else "dm.hold([]), dm.release()")

    def step(self, what: str, who: str, action: str, *args, hold=()) -> tuple[int, dict]:
        bot = self.bots[who]
        return self._run(what, who, f"{action} {list(args)}", lambda: getattr(bot, action)(*args), hold)

    def screen(self, what: str, who: str, js: str, hold=()) -> tuple[int, dict]:
        def act():
            v = self.bots["host"].get_state().get("v", 0)
            done = self.eval(who, js)
            time.sleep(TOAST_WAIT)
            return 200, {"v": v, "screen": done, "refused": self.eval(who, RED_TOASTS)}

        return self._run(what, who, f"on screen: {js}", act, hold)

    def _run(self, what: str, who: str, sent: str, act, hold) -> tuple[int, dict]:
        self.count += 1
        before = self.bots["host"].beats[-1]["seq"] if self.bots["host"].beats else 0
        print(f"--- {self.count:02d} {what}", flush=True)
        if hold:
            self.hold(list(hold))
        started = time.monotonic()
        status, body = act()
        held: list[str] = []
        settled = self.settle(int(body.get("v", 0) or 0), held)
        seconds = time.monotonic() - started
        if hold:
            self.hold([])
        shots = self.shot(_slug(what))
        record = {
            "what": what,
            "who": who,
            "sent": sent,
            "status": status,
            "body": body,
            "seconds": round(seconds, 1),
            "settled": settled,
            "beats": self.bots["host"].beats_since(before),
            "problems": checks.all_checks(self.bots["host"].beats, self.bots["guest"].beats)
            + self.screen_checks()
            + [f"{who} screen refused the click: {text}" for text in body.get("refused") or []],
            "shots": held + shots,
        }
        self.steps.append(record)
        if status != 200:
            print(f"    refused {status}: {body.get('error')}", flush=True)
        return status, body

    def screen_checks(self) -> list[str]:
        """Both screens show the same v and the same current fighter as the table."""
        table = self.bots["host"].get_state()
        want = (table["v"], (table.get("fight") or {}).get("current"))
        out = []
        for who in EYES:
            try:
                seen = self.eval(who, "(() => { const s = dm.latest(); return [s.v, s.fight && s.fight.current]; })()")
            except RuntimeError as err:
                seen = str(err)
            if not isinstance(seen, list) or tuple(seen) != want:
                out.append(f"{who} screen shows v/current {seen}, the table {list(want)}")
        return out

    def state(self) -> dict:
        return self.bots["host"].get_state()

    def _print(self, _bot, beat: dict) -> None:
        print(checks.one_line(beat) or "", end="\n" if checks.one_line(beat) else "", flush=True)

    def write(self) -> Path:
        beats = self.bots["host"].beats
        (self.dir / "beats.jsonl").write_text("".join(json.dumps(b) + "\n" for b in beats), encoding="utf-8")
        for who in EYES:
            try:
                seen = self.eval(who, "dm.moments(0)")
            except RuntimeError:
                seen = []
            self.moments[who] = seen if isinstance(seen, list) else []
            text = "".join(json.dumps(m) + "\n" for m in self.moments[who])
            (self.dir / f"moments-{who}.jsonl").write_text(text, encoding="utf-8")
        path = self.dir / "report.md"
        path.write_text(report(self, beats), encoding="utf-8")
        return path


def _slug(text: str) -> str:
    keep = "".join(c if c.isalnum() else "-" for c in text.lower())
    return "-".join(part for part in keep.split("-") if part)[:40]


def report(play: Play, beats: list[dict]) -> str:
    lines = [f"# Two screens: {play.dir.name}", "", f"{time.strftime('%Y-%m-%d %H:%M')}, port {PORT}.", ""]
    lines += ["## What the slice promised", ""]
    lines += [f"- [{'x' if ok else ' '}] {what}" for what, ok in promises(beats, play.steps)]
    lines += ["", "## Who speaks, as each screen showed it", ""] + marks(play.moments)
    lines += ["", "## Notes", ""] + [f"- {note}" for note in play.notes] + [""]
    for n, step in enumerate(play.steps, 1):
        lines += [f"## {n}. {step['what']} ({step['who']})", ""]
        answer = step["body"].get("error") or ("ok" if step["status"] == 200 else step["body"])
        lines += [f"- sent: `{step['sent']}` -> {step['status']} {answer}"]
        lines += [f"- {step['seconds']} s, both screens caught up: {step['settled']}"]
        lines += [f"- check: {p}" for p in step["problems"]] or ["- checks: all held"]
        lines += [""] + [f"    {checks.one_line(b)}" for b in step["beats"] if checks.one_line(b)] + [""]
        lines += [f"![{shot}]({shot})" for shot in step["shots"]] + [""]
    return "\n".join(lines)
