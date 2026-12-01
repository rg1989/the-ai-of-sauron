"""The mock's scripted story: the lobby commands, what a player says (a DM reply with lines, or a fight, or a
pass that ends the turn), the opening, and the Underburrow's arrival cutscene. Replies run in a thread: the floor
closes ("The DM is thinking."), the lines come, then the floor waits for every screen."""

import threading
import time

from tools.mock import actions, cast, fight
from tools.mock.actions import ok, refuse
from tools.mock.zone import find_path

THINK_S = 1.2
FIGHT_WORDS = ("fight", "attack", "charge", "grab")
REFUSE_WORDS = ("bush", "dragon")


# ---- the lobby
def name(t, client: str, body: dict) -> tuple[int, dict]:
    text = str(body.get("name", "")).strip()[:24]
    if not text:
        return refuse(400, "A name, please.")
    t.player(client)["name"] = text
    t.state_beat()
    return ok(t)


def claim(t, client: str, body: dict) -> tuple[int, dict]:
    hero_id = body.get("hero")
    if t.phase != "lobby":
        return refuse(409, "The game has begun.")
    if hero_id not in [r[0] for r in cast.READY]:
        return refuse(400, "There is no such hero.")
    if any(s["hero"] == hero_id for s in t.seats):
        return refuse(409, "Someone took that hero.")
    seat_id = max([s["id"] for s in t.seats], default=0) + 1
    t.seats.append({"id": seat_id, "hero": hero_id, "owner": client})
    t.state_beat()
    return ok(t)


def unclaim(t, client: str, body: dict) -> tuple[int, dict]:
    seat = t.seat_by_id(body.get("seat"))
    if not seat or seat["owner"] != client:
        return refuse(403, "That is not your seat.")
    t.seats.remove(seat)
    t.state_beat()
    return ok(t)


def begin(t, client: str, _body: dict) -> tuple[int, dict]:
    if client != t.host:
        return refuse(403, "Only the host begins.")
    if not t.seats:
        return refuse(409, "Take a hero first.")
    away = [t.players[s["owner"]]["name"] for s in t.seats if not t.players[s["owner"]]["online"]]
    if away:
        return refuse(409, f"Waiting for {', '.join(away)} to come back.")
    t.phase = "play"
    for index, seat in enumerate(t.seats):
        t.figures[seat["hero"]] = cast.hero(seat["hero"], seat["id"], index)
    for person in cast.scene_people():
        t.figures[person["id"]] = person
    t.close_floor("The story is beginning.", "dm")
    reply_later(t, opening)
    return ok(t)


def new(t, client: str, _body: dict) -> tuple[int, dict]:
    if client != t.host:
        return refuse(403, "Only the host starts a new game.")
    t.new_game()
    t.state_beat()
    return ok(t)


def opening(t) -> None:
    t.say_line(
        "narrator",
        "Thimblewick, the morning after the Great Sneeze. Pages of the Grand Bestiary drift "
        "over the rooftops like lost washing.",
        "warm, storybook",
    )
    t.say_line(
        "professor-barnaby-quillfeather",
        "Heroes! Splendid. The Bestiary has sneezed itself empty, and "
        "two kobolds have run off with the Bloomfest pies.",
        "flustered, kindly",
    )
    t.say_line("folio", "Ahem. They went down Well Lane. Mind the crumbs.", "dry, bookish")


# ---- saying
def say(t, client: str, body: dict) -> tuple[int, dict]:
    hero, bad = actions.my_hero(t, client, body.get("seat"))
    if bad:
        return bad
    text = str(body.get("text", "")).strip()
    bad = actions.first_refusal(actions.floor_refusal(t), actions.turn_refusal(t, hero), _word_refusal(text))
    if bad:
        return bad
    t.say_line(hero["id"], text)
    if t.fight and actions.PASS_WORDS.search(text):
        fight.advance(t)
        return ok(t)
    t.close_floor("The DM is thinking.", "dm")
    reply_later(t, lambda table: answer(table, hero, text))
    return ok(t)


def _word_refusal(text: str) -> tuple | None:
    if not text:
        return refuse(400, "Say something.")
    if any(word in text.lower() for word in REFUSE_WORDS):
        return refuse(409, "Nothing like that is here. Look at the board: only what it shows is here.")
    return None


def answer(t, hero: dict, text: str) -> None:
    lowered = text.lower()
    foes = [f["id"] for f in t.figures.values() if f["side"] == "foe" and fight.here(t, f["id"])]
    if not t.fight and foes and any(word in lowered for word in FIGHT_WORDS):
        t.say_line("narrator", f"{hero['name']} squares up. The kobolds clutch their pies and bare tiny teeth.")
        t.say_line("gorp", "Gorp not share! Gorp never share!", "growly, stubborn")
        fight.start(t, foes)
        return
    if t.fight:
        fight.spend(t, action=True)
        t.state_beat()
        t.say_line("narrator", f"{hero['name']}'s words hang in the air. The kobolds trade a nervous look.")
        fight.end_if_spent(t)
        return
    speaker = "nib" if fight.here(t, "nib") else "folio"
    t.say_line("narrator", f"{hero['name']} does just that. Somewhere nearby, a pie crust crackles.")
    t.say_line(speaker, "Nothing to see here! Absolutely no pies!", "squeaky, guilty")


def reply_later(t, script) -> None:
    def run():
        time.sleep(THINK_S)
        with t.lock:
            script(t)
            t.await_screens()

    threading.Thread(target=run, daemon=True).start()


# ---- the Underburrow's arrival cutscene
TOLL_GATE = {
    "id": "toll-gate",
    "title": "The Toll-Bridge Company",
    "backdrop": "/art/cutscenes/runaway-bestiary/toll-gate.jpg",
}


def arrived(t, zone_id: str) -> None:
    if zone_id != "underburrow" or "toll-gate" in t.played:
        return
    t.played.add("toll-gate")
    t.close_floor("A cutscene plays.", "cutscene")
    reply_later(t, toll_gate)


def toll_gate(t) -> None:
    t.cutscene = "toll-gate"
    t.emit("cutscene", on=True, **TOLL_GATE)
    _walk_to(t, "snikk", [5, 11])
    _walk_to(t, "fizzwick", [6, 11])
    t.say_line(
        "snikk",
        "Welcome, welcome, to the Toll-Bridge Company! One pie per crossing, no refunds!",
        "fast-talking, salesy",
    )
    t.say_line("fizzwick", "Two pies on Tuesdays. It is not Tuesday. Probably.", "nasal, pedantic")
    t.cutscene = None
    t.emit("cutscene", on=False, id="toll-gate")
    _walk_to(t, "snikk", [11, 12])
    _walk_to(t, "fizzwick", [13, 12])


def _walk_to(t, fid: str, cell) -> None:
    figure = t.figures[fid]
    path = find_path(t.zones[t.zone], figure["cell"], cell, fight.taken_cells(t, fid))
    if not path or len(path) < 2:
        return
    figure["cell"] = list(cell)
    t.emit("cue", cue="walk", who=fid, path=path)
