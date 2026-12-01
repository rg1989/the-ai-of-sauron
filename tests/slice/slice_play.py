"""The first slice as played (tests/slice/test_slice*.py): the play, its milestones and the beats between them."""

from game.table.errors import Refused
from tests.table.tables import Screens, do, reply, say

HIRE = reply(
    do("spawn", kind="kobold", name="Pip", near="roman", side="friend"),
    do("join_party", who="pip"),
    say("pip", "Pip knows every rung of that ladder, boss!", "eager"),
)
MAX_TURNS = 40
SEED = 6  # a fixed rng under which the heroes win (tools: any seed plays; this one shows every promise)


class Play:
    """The slice as played, with the seq of each milestone."""

    def __init__(self, screens: Screens):
        self.screens = screens
        self.table = screens.table
        self.marks: dict[str, int] = {}
        self.refusals: dict[str, Refused] = {}

    def mark(self, name: str) -> None:
        self.marks[name] = self.screens.last_seq()

    def fight(self):
        return self.table.game.fight

    def seat_of(self, hero: str) -> tuple[str, int]:
        seat = self.table.game.seat_of(hero)
        return ("host" if seat.owner == "host" else "guest"), seat.id

    def current(self) -> str:
        return self.fight().current

    def other(self, hero: str) -> str:
        return "nina" if hero == "roman" else "roman"


def _walk_on(play: Play, who: str, hero: str, cell: list[int], tries: int = 3) -> None:
    """Walk to `cell`, again when the walk stopped short because the hero spotted a hostile (game/rules/watch.py
    spot_at), as a player clicks again; until a fight starts or the hero is there."""
    seat = 1 if who == "host" else 2
    for _ in range(tries):
        if play.fight() is not None or list(play.table.game.figures[hero].cell) == cell:
            return
        play.screens.do(who, "walk", seat=seat, cell=cell)


def play_slice(screens: Screens) -> Play:
    play = Play(screens)
    screens.lobby()
    play.mark("begun")
    screens.do("host", "walk", seat=1, cell=[8, 14])  # the tower's door: from inside, the heroes see only the room
    play.mark("at the door")
    _walk_on(play, "host", "roman", [10, 17])
    play.mark("roman walked")
    _walk_on(play, "guest", "nina", [11, 19])
    if play.fight() is None:  # as tools/playthrough/slice.py: nobody noticed Nina, so Roman walks closer
        _walk_on(play, "host", "roman", [10, 20])
    play.mark("fight")
    assert play.fight() is not None, "the pie thieves did not notice the heroes"
    _turns(play)
    _fight_to_the_end(play)
    play.mark("fight over")
    screens.do("host", "say", seat=1, text="I hire a guide to take us down the well")
    play.mark("hired")
    screens.do("host", "walk", seat=1, cell=[9, 23])
    screens.do("host", "travel", seat=1, exit=[9, 25])
    play.mark("arrived")
    return play


def _turns(play: Play) -> None:
    """On the first hero's turn: the wrong seat, a say that does nothing, End turn; on the next: I pass my turn."""
    hero = play.current()
    who, seat = play.seat_of(hero)
    other_who, other_seat = play.seat_of(play.other(hero))
    try:
        play.screens.do(other_who, "say", seat=other_seat, text="I grab the pie!")
    except Refused as refused:
        play.refusals["wrong seat"] = refused
    play.screens.do(who, "say", seat=seat, text="I look around the lane")
    play.marks["looked"] = play.screens.last_seq()
    play.marks["looked hero"] = hero
    play.marks["still mine"] = play.current() == hero and not play.fight().action_used
    play.screens.do(who, "end_turn", seat=seat)
    play.marks["ended"] = play.current() != hero
    hero = play.current()
    who, seat = play.seat_of(hero)
    calls = len(play.table.brain.calls)
    before = play.screens.last_seq()
    play.screens.do(who, "say", seat=seat, text="I pass my turn")
    turns = [b["who"] for b in play.screens.since(before) if b.get("cue") == "turn"]
    play.marks["passed"] = bool(turns) and turns[0] != hero
    play.marks["pass calls"] = [u for _, u in play.table.brain.calls[calls:] if "I pass my turn" in u.split("NOW:")[-1]]


def _fight_to_the_end(play: Play) -> None:
    """Every hero turn: attack Nib while he stands, else Gorp; then end the turn."""
    for _ in range(MAX_TURNS):
        if play.fight() is None:
            return
        hero = play.current()
        who, seat = play.seat_of(hero)
        nib = play.table.game.figures["nib"]
        target = "nib" if nib.status == "here" else "gorp"
        play.screens.do(who, "attack", seat=seat, target=target)
        if play.fight() is not None and play.current() == hero:
            play.screens.do(who, "end_turn", seat=seat)
    raise AssertionError("the fight did not end")


def beats(play: Play, after: str | None = None, until: str | None = None) -> list[dict]:
    low = play.marks[after] if after else 0
    high = play.marks[until] if until else float("inf")
    return [b for b in play.screens.beats["host"] if low < b["seq"] <= high]


def figures_of(beat: dict) -> dict:
    return {f["id"]: f for f in beat["state"]["figures"]}
