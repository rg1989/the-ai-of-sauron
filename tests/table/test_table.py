"""The table (docs/integration.md sections 1 and 7): the http.Table protocol, publishing, voices, saves, the tick."""

import pytest

from game.state import store
from game.table.errors import Refused
from game.table.identity import Player
from tests.table.real_world import real_game
from tests.table.tables import GUEST, HOST, Clock, Screens, close, make_table


@pytest.fixture
def table(tmp_path):
    made = make_table(tmp_path)
    yield made
    close(made)


def test_a_new_table_is_a_lobby_whose_snapshot_lists_the_ready_heroes(table):
    state = table.state(HOST)
    assert state["phase"] == "lobby" and state["game"] == "g-test"
    assert [h["id"] for h in state["ready"]][:2] == ["roman", "nina"]
    assert set(state["ready"][0]) == {"id", "name", "hero_name", "species", "class", "taken_by"}
    assert state["map"]["name"] == "Thimblewick"


def test_a_lobby_card_names_the_heros_own_race_when_its_sheet_has_one(table):
    # play-2 finding 19: Roman's card read "elf wizard" while his looks say half-elf (the rules species is elf)
    roman = next(h for h in table.state(HOST)["ready"] if h["id"] == "roman")
    assert roman["species"] == "half-elf"


def test_hello_says_who_i_am_whether_i_host_the_state_and_the_last_lines(table):
    table.subscribe(HOST)
    table.command(HOST, "name", {"name": "Roman"})
    hello = table.hello(HOST)
    assert hello["me"] == {"id": "host", "name": "Roman", "host": True}
    assert hello["state"]["seq"] == table.beats.last_seq()
    assert hello["log"] == []
    assert table.hello(GUEST)["me"]["host"] is False


def test_the_first_player_in_hosts_and_this_mac_always_takes_the_host(table):
    table.subscribe(GUEST)
    assert table.game.host == "guest-1"
    table.subscribe(HOST)
    assert table.game.host == "host"


def test_hello_log_holds_the_last_forty_lines_without_their_state(tmp_path):
    table = make_table(tmp_path)
    try:
        screens = Screens(table)
        screens.lobby()
        log = table.hello(HOST)["log"]
        assert log and all(b["kind"] == "line" and "state" not in b for b in log)
        assert log[0]["text"].startswith("In the Dappled Downs")
    finally:
        close(table)


def test_publish_numbers_beats_gives_a_new_v_to_each_change_and_a_state_to_each_line(table):
    game = real_game()
    events = [
        {"kind": "line", "by": "narrator", "name": "Narrator", "text": "A crash!", "mood": "bright"},
        {"kind": "cue", "cue": "walk", "who": "nib", "path": [[10, 22]], "state": table.view(game)},
        {"kind": "line", "by": "nib", "name": "Nib", "text": "Mine!", "mood": "squeaky"},
        {"kind": "line", "by": "roman", "name": "Roman", "text": "Give it back.", "mood": ""},
    ]
    v0 = table.game.v
    beats = table.publish(events, game)
    seqs = [b["seq"] for b in beats]
    assert seqs == sorted(seqs) and len(set(seqs)) == 4
    assert beats[1]["v"] == v0 + 1 and beats[1]["state"]["v"] == v0 + 1 and beats[1]["state"]["seq"] == seqs[1]
    assert all("state" in b for b in beats)
    assert "nib" in [f["id"] for f in beats[2]["state"]["figures"]]
    assert table.game is game and game.seq == seqs[-1]


def test_a_line_by_the_narrator_or_a_figure_is_voiced_and_a_heros_line_is_not(table):
    game = real_game()
    events = [
        {"kind": "line", "by": "narrator", "name": "Narrator", "text": "A crash!", "mood": ""},
        {"kind": "line", "by": "nib", "name": "Nib", "text": "Mine!", "mood": ""},
        {"kind": "line", "by": "roman", "name": "Roman", "text": "Give it back.", "mood": ""},
    ]
    narrator, nib, roman = table.publish(events, game)
    assert narrator["audio"] == f"/audio/g-test/{narrator['seq']}.wav" and narrator["ms"] > 0
    assert nib["audio"] == f"/audio/g-test/{nib['seq']}.wav"
    assert roman["audio"] is None
    assert table.audio(f"g-test/{nib['seq']}.wav", 5).startswith(b"RIFF")
    assert nib["clips"] == [nib["audio"]] and roman.get("clips") is None


def test_a_long_line_is_voiced_as_sentence_clips_and_its_length_is_their_sum(table):
    game = real_game()
    first = "Folio flutters over the well rope, pages rustling thoughtfully."
    second = "A guide, dear Roman? Alas, none in sight. Only this rope, this pie, and my excellent spine!"
    event = {"kind": "line", "by": "narrator", "name": "Narrator", "text": f"{first} {second}", "mood": ""}
    [line] = table.publish([event], game)
    seq = line["seq"]
    assert line["audio"] == f"/audio/g-test/{seq}.wav"
    assert line["clips"] == [f"/audio/g-test/{seq}.wav", f"/audio/g-test/{seq}-1.wav"]
    voice = "narrator"
    assert line["ms"] == table.speaker.estimate_ms(first, voice) + table.speaker.estimate_ms(second, voice)
    assert all(table.audio(url.removeprefix("/audio/"), 5).startswith(b"RIFF") for url in line["clips"])


def test_every_publish_saves_the_game_and_a_new_table_goes_on_from_the_save(tmp_path):
    table = make_table(tmp_path)
    try:
        table.publish([{"kind": "line", "by": "narrator", "name": "Narrator", "text": "Hello.", "mood": ""}])
        assert table.idle(5)
        saved = store.load(tmp_path / "saves" / "current.json")
        assert saved.seq == table.beats.last_seq()
    finally:
        close(table)
    again = make_table(tmp_path, mode=None)  # the saved lobby is the menu, its seq goes on
    try:
        beat = again.publish_state()
        assert beat["seq"] == saved.seq + 1
    finally:
        close(again)


def test_presence_changes_publish_a_state_beat_and_the_grace_runs_on_the_clock(tmp_path):
    clock = Clock()
    table = make_table(tmp_path, clock=clock)
    try:
        q = table.subscribe(GUEST)
        assert q.get_nowait()["state"]["seats"] == []
        table.unsubscribe(GUEST, q)
        table.tick()
        assert table.online_ids() == ["guest-1"]
        clock.advance(11)
        before = table.beats.last_seq()
        table.tick()
        assert table.online_ids() == [] and table.beats.last_seq() == before + 1
        table.tick()
        assert table.beats.last_seq() == before + 1
    finally:
        close(table)


def test_transcribe_checks_the_seat_and_says_so_when_nothing_was_heard(tmp_path):
    heard = []

    def hear(audio, ext, hint):
        heard.append((audio, ext))
        if audio == b"bad":
            raise RuntimeError("no engine")
        return "I open the door"

    table = make_table(tmp_path, hear=hear)
    try:
        table.game = real_game()
        assert table.transcribe(HOST, 1, b"webm", "webm") == "I open the door"
        with pytest.raises(Refused) as not_mine:
            table.transcribe(Player("stranger", ""), 1, b"webm", "webm")
        assert not_mine.value.status == 403
        with pytest.raises(Refused, match="could not make out"):
            table.transcribe(HOST, 1, b"bad", "webm")
    finally:
        close(table)


def test_a_command_is_logged_and_its_refusal_keeps_the_reason(table, caplog):
    caplog.set_level("INFO", logger="game.table")
    with pytest.raises(Refused) as refused:
        table.command(HOST, "say", {"seat": 1, "text": "hi"})
    assert refused.value.reason == "The story has not begun yet."
    assert "cmd say" in caplog.text


def test_stop_ends_every_stream(tmp_path):
    table = make_table(tmp_path)
    q = table.subscribe(HOST)
    close(table)
    beats = []
    while not q.empty():
        beats.append(q.get_nowait())
    assert beats[-1] is None


def test_the_lobby_lists_the_players_at_the_table_with_the_host_and_who_is_away(table):
    table.subscribe(HOST)
    table.command(HOST, "name", {"name": "Roman"})
    q = table.subscribe(GUEST)
    table.command(GUEST, "name", {"name": "Nina"})
    table.command(HOST, "claim", {"hero": "roman"})
    players = {p["id"]: p for p in table.state(GUEST)["players"]}
    assert players["host"] == {"id": "host", "name": "Roman", "online": True, "host": True, "watching": False}
    assert players["guest-1"] == {"id": "guest-1", "name": "Nina", "online": True, "host": False, "watching": True}
    table.unsubscribe(GUEST, q)
    table.clock.now += 60
    assert {p["id"]: p["online"] for p in table.state(HOST)["players"]} == {"host": True, "guest-1": False}


def test_a_nameless_player_with_no_hero_is_listed_as_watching_in_play_too(table):
    table.subscribe(HOST)
    table.command(HOST, "name", {"name": "Roman"})
    table.command(HOST, "claim", {"hero": "roman"})
    table.subscribe(type(HOST)("c-0fc01ecf7e7e", ""))
    table.command(HOST, "begin", {})
    assert table.idle(20)
    players = {p["id"]: p for p in table.state(HOST)["players"]}
    assert players["c-0fc01ecf7e7e"] == {
        "id": "c-0fc01ecf7e7e",
        "name": "",
        "online": True,
        "host": False,
        "watching": True,
    }
    assert players["host"]["watching"] is False
