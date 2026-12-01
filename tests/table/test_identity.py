"""Who sent a request: a hub user, this Mac (the host), or a screen's own client id (the hub contract)."""

from game.table.identity import NO_ID, Player, identify, outsider

KEY = "k3y"
HUB = {"X-Gate-Key": KEY, "X-Gate-User-Id": "17", "X-Gate-User-Name": "Dana", "Host": "hub.example"}


def test_a_hub_user_is_gate_and_their_id():
    assert identify(HUB, "abc", KEY) == Player("gate:17", "Dana")


def test_a_wrong_gate_key_falls_back_to_the_client_id():
    assert identify({**HUB, "X-Gate-Key": "nope"}, "abc", KEY) == Player("abc", "")


def test_gate_headers_are_never_trusted_without_a_key_set():
    assert identify(HUB, "abc", "") == Player("abc", "")


def test_a_non_ascii_gate_key_does_not_raise():
    assert identify({"X-Gate-Key": "kéy", "Host": "x"}, "abc", KEY) == Player("abc", "")


def test_a_valid_gate_key_with_no_user_id_is_nobody():
    assert identify({"X-Gate-Key": KEY, "X-Gate-User-Id": "", "Host": "x"}, "abc", KEY) == Player("", "")
    assert identify({"X-Gate-Key": KEY, "Host": "x"}, "abc", KEY) == Player("", "")


def test_hub_names_are_url_decoded_and_cut_to_24():
    hub = {**HUB, "X-Gate-User-Name": "%D7%A8%D7%95%D7%9E%D7%9F"}
    assert identify(hub, "", KEY) == Player("gate:17", "רומן")
    long = {**HUB, "X-Gate-User-Name": "A" * 40}
    assert identify(long, "", KEY).name == "A" * 24


def test_hub_ids_are_cut_to_64():
    hub = {**HUB, "X-Gate-User-Id": "g" * 100}
    assert identify(hub, "", KEY).id == "gate:" + "g" * 64


def test_this_mac_is_the_host_by_name_ip_and_ipv6():
    for host in ("localhost:8800", "localhost", "127.0.0.1:8800", "[::1]:8800", "LOCALHOST:8800"):
        assert identify({"Host": host}, "abc", "") == Player("host", ""), host


def test_a_tunnelled_request_is_never_this_mac():
    assert identify({"Host": "localhost:8800", "Cf-Ray": "8f00-TLV"}, "abc", "") == Player("abc", "")


def test_guest_dot_localhost_is_a_second_player_on_this_mac():
    assert identify({"Host": "guest.localhost:8800"}, "c-7f3a", "") == Player("c-7f3a", "")
    assert identify({"Host": "guest.localhost"}, "c-7f3a", "") == Player("c-7f3a", "")


def test_a_wifi_screen_uses_its_client_id_cut_to_64():
    assert identify({"Host": "192.168.1.5:8800"}, "abc", "") == Player("abc", "")
    assert identify({"Host": "192.168.1.5:8800"}, "x" * 80, "").id == "x" * 64


def test_no_client_id_is_nobody():
    assert identify({"Host": "192.168.1.5:8800"}, "", "") == Player("", "")
    assert identify({}, "", "") == Player("", "")
    assert NO_ID == "Open this page again: it has no player id."


def test_on_the_hub_only_gate_players_and_this_mac_get_in():
    assert not outsider("abc", "") and not outsider("", "")
    assert outsider("abc", KEY) and outsider("", KEY)
    assert not outsider("gate:9", KEY) and not outsider("host", KEY)


def test_a_screen_can_never_send_itself_the_host_id():
    """Only this Mac is "host": a client id "host" through the tunnel or on the Wi-Fi is nobody (refused)."""
    assert identify({"Host": "dnd.example.org", "Cf-Ray": "abc"}, "host", KEY) == Player("", "")
    assert identify({"Host": "192.168.1.5:8800"}, "host", "") == Player("", "")
    assert identify({"Host": "guest.localhost:8800"}, "host", "") == Player("", "")


def test_a_screen_can_never_send_itself_a_gate_id():
    """Only the gate makes "gate:" ids: a sent one is nobody, so the hub turns it away."""
    assert identify({"Host": "dnd.example.org", "Cf-Ray": "abc"}, "gate:17", KEY) == Player("", "")
    assert identify({"Host": "192.168.1.5:8800"}, "gate:x", "") == Player("", "")
    assert outsider(identify({"Host": "dnd.example.org"}, "gate:17", KEY).id, KEY)
