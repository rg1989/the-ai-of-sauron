"""A table in play on the real Thimblewick for the message-sorting, feelings and persuasion tests
(docs/decisions.md sections 4 to 6), and the decider's answers those tests script.

`Sorts` answers the sorting ask by the words of a place (it finds the place's option id in the question it is
sent, as the real model would), then pops the answers scripted after it (feelings, persuasion).
"""

import copy

from game.decide.fake import FakeDecider
from game.dm.brain import BrainError
from game.state.model import Fight
from game.table.identity import Player
from tests.table.real_world import real_game
from tests.table.tables import HOST, Echo, close, make_table

P2 = Player("p2", "")  # the owner of seat 2 in real_game()
SQUARE = {"roman": "Y16", "nina": "Z16"}  # by the Bloomfest stage; Maple and the statue to the south
BY_MAPLE = {"roman": "W23", "nina": "Y23"}  # beside Maple (X24)
NORTH_OF_THIEVES = {"roman": "K18", "nina": "H10"}  # a walk to the old well passes Nib and Gorp


def choice(odds: dict) -> dict:
    top = max(odds, key=odds.get)
    return {"type": "choice", "choice": top, "probabilities": dict(odds), "confidence": odds[top]}


def score(value: float, size: int = 5) -> dict:
    legend = {str(n): str(n) for n in range(size)}
    return {"type": "score", "score": value, "legend": legend, "probabilities": {k: 1 / size for k in legend}}


class Sorts(FakeDecider):
    """The sorting ask answered: `doing` odds and `place` (its words, or None) at probability `sure`. `fooling`: the
    scores the judge of the DM's patience (game/table/patience_judge.py, the DM's own model) gives, in order (none
    left: no answer); sorting_table hands them to the table's judge (JudgeOf), which keeps its asks in `judged`."""

    def __init__(self, doing: dict | None, place: str | None = None, sure: float = 0.93, then=(), fooling=()):
        super().__init__(*then)
        self.doing = doing
        self.place = place
        self.sure = sure
        self.fooling = list(fooling)
        self.judged: list[tuple[str, object, dict]] = []

    def ask(self, model, state, questions):
        if "doing" in questions:
            self.calls.append((model, copy.deepcopy(state), copy.deepcopy(questions)))
            if self.doing is None:
                return None
            return {"doing": choice(self.doing), "where": choice(self._where(questions["where"]["criteria"]))}
        return super().ask(model, state, questions)

    def _where(self, criteria: dict) -> dict:
        found = next((pid for pid, words in criteria.items() if words == self.place), None)
        if found is None:
            return {"none": 0.9, **{pid: 0.1 / len(criteria) for pid in criteria if pid != "none"}}
        rest = (1 - self.sure) / (len(criteria) - 1)
        return {pid: (self.sure if pid == found else rest) for pid in criteria}


WALK = {"walk": 0.98, "pass": 0.01, "other": 0.01}
OTHER = {"walk": 0.2, "pass": 0.02, "other": 0.78}
PASS = {"walk": 0.005, "pass": 0.99, "other": 0.005}


class JudgeOf:
    """The table's judge in a test: it answers each ask with the next of `decider.fooling` and keeps the asks (system,
    user) in `decider.judged`; none left: no answer (the judge then scores 0)."""

    def __init__(self, decider):
        self.decider = decider

    def reply(self, system: str, user: str, room: int = 0) -> dict:
        self.decider.judged.append((system, user))
        if not self.decider.fooling:
            raise BrainError("no score scripted")
        return {"score": self.decider.fooling.pop(0)}


def sorting_table(tmp_path, decider, heroes=SQUARE, brain=None, fight=False, noticed=("pie-thieves",)):
    """(table, brain): the real Thimblewick in play with both owners online, `decider` as the table's and its
    scripted `fooling` as the table's judge."""
    brain = brain if brain is not None else Echo()
    table = make_table(tmp_path, brain=brain)
    table.decider = decider
    table.judge = JudgeOf(decider) if isinstance(decider, Sorts) else None
    game = real_game(heroes)
    game.noticed = list(noticed)
    game.figures["folio"].cell = game.figures["nina"].cell[0] + 1, game.figures["nina"].cell[1]  # Folio by them
    if fight:
        game.fight = Fight(order=["roman", "nina", "nib", "gorp"], move_left=7)
    with table.lock:
        table.game = game
    queues = [table.subscribe(HOST), table.subscribe(P2)]
    return table, brain, queues[0]


def heard(q) -> list[dict]:
    beats = []
    while not q.empty():
        beat = q.get_nowait()
        if beat is not None:
            beats.append(beat)
    return beats


def says(table, text: str, seat: int = 1) -> None:
    player = HOST if seat == 1 else P2
    table.command(player, "say", {"seat": seat, "text": text})
    assert table.idle(20)


__all__ = ["close"]
