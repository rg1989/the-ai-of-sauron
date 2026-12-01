"""What `make` prints while the game starts (game/start_lines.py): one short line a step, a mark for a step that
needs the host's eye, and at the end where to play, plainly."""

import io

from game import start_lines


def test_a_step_is_one_short_marked_line():
    out = io.StringIO()
    start_lines.step("Port 8800 is free", out)
    start_lines.step("The DM has no key", out, ok=False)
    assert out.getvalue() == "  ✓ Port 8800 is free\n  ! The DM has no key\n"


def test_the_end_says_where_to_play_seat_two_and_how_to_stop():
    out = io.StringIO()
    start_lines.where_to_play("127.0.0.1", 8800, out)
    text = out.getvalue()
    assert "Play:" in text and "http://localhost:8800" in text
    assert "http://guest.localhost:8800" in text and "http://watch.localhost:8800" in text
    assert "Ctrl+C" in text and "make stop" in text


def test_a_game_open_to_the_wifi_says_how_friends_join():
    out = io.StringIO()
    start_lines.where_to_play("0.0.0.0", 8801, out)
    text = out.getvalue()
    assert "http://localhost:8801" in text
    assert "Invite friends" in text
