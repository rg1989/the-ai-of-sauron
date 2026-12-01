"""A shot of a calm note while it shows (a mishap's, a bond's, a quest's): act_drive's CATCH.

    CATCH="mishap" uv run python -m tools.playthrough.act_drive <run> say 1 "..."

While the command runs, the guest's screen is asked every half second for the notes at the top of its page
(`#toasts .toast`). The first time one holds the words (any case), both screens are shot (act_drive's `shot`,
labelled `note-<words>`) and the notes are printed. A beat's note shows for 7 s (web/js/main.js), so a note that
comes before the DM's lines is caught while the DM still answers. Nothing is caught: nothing is shot.

    watch(words, eye, port, shoot, until=240.0) -> Catcher | None   eye: act_drive's (tools/eye.mjs); shoot() the shots
    Catcher.finish(grace=8.0)                                    the command is done: wait a little, then stop looking
"""

import threading
import time

NOTES_JS = "JSON.stringify([...document.querySelectorAll('#toasts .toast')].map((n) => n.textContent))"
EVERY = 0.5  # seconds between two looks


class Catcher:
    def __init__(self, words: str, eye, port: int, shoot, until: float):
        self.words = words.lower()
        self.look = lambda: eye("eval", NOTES_JS, str(port), timeout=30)
        self.shoot = shoot
        self.until = until
        self.caught = ""
        self._done = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def _run(self) -> None:
        deadline = time.monotonic() + self.until
        while time.monotonic() < deadline and not self._done.is_set():
            notes = self.look() or ""
            if self.words in notes.lower():
                self.caught = notes
                print("caught:", notes)
                self.shoot()
                return
            time.sleep(EVERY)

    def finish(self, grace: float = 8.0) -> None:
        self._thread.join(grace)
        self._done.set()
        self._thread.join(30)
        if not self.caught:
            print(f"caught: no note with {self.words!r}")


def watch(words: str, eye, port: int, shoot, until: float = 240.0) -> Catcher | None:
    if not words:
        return None
    catcher = Catcher(words, eye, port, shoot, until)
    catcher._thread.start()
    return catcher
