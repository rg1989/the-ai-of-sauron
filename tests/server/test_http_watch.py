"""GET /api/watch?id=<figure> (docs/sight-and-sneak.md section 4) goes to the table's watch read with the request's
player and answers its JSON as it is; a refusal has its status. POST /api/sneak is a command like the others."""

from game.table.identity import Player

GUEST = {"Host": "guest.localhost:8800", "X-Client": "c-7f3a"}


def test_the_watch_of_a_figure_is_read_from_the_table(running):
    status, reply = running.json("/api/watch?id=nib", headers=GUEST)
    assert status == 200 and reply == {"id": "nib", "sees": [[10, 23]], "sneak": [], "walks": [[9, 22]]}
    assert running.table.calls[-1] == ("watch", Player("c-7f3a", ""), "nib")


def test_a_figure_out_of_sight_is_404_in_words(running):
    assert running.json("/api/watch?id=grand-pie", headers=GUEST) == (404, {"error": "Not in sight."})
    assert running.json("/api/watch", headers=GUEST) == (404, {"error": "Not in sight."})


def test_sneak_is_a_command(running):
    assert running.json("/api/sneak", {"seat": 1, "on": True}, GUEST)[0] == 200
    assert running.table.calls[-1] == ("command", Player("c-7f3a", ""), "sneak", {"seat": 1, "on": True})
