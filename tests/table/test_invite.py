"""The invite of a multiplayer lobby (docs/SPEC.md section 5b, ported from the old dm/server/lobby.py invite()): the
hub address (DM_PUBLIC_URL), the same-Wi-Fi address only when the server listens beyond this Mac (DM_HOST), and the
second window on this Mac. Each is None when it does not apply. Finding the Wi-Fi address sends nothing (a UDP
socket only picks the interface); here it is injected."""

from game.table.invite import Address, invite


def wifi() -> str:
    return "192.168.1.23"


def no_network() -> str:
    raise OSError("no network")


def test_on_this_mac_only_the_second_window_is_offered():
    assert invite(Address("127.0.0.1", 8800), wifi) == {"url": None, "lan": None, "here": "http://guest.localhost:8800"}


def test_localhost_and_the_loopback_of_ipv6_stay_on_this_mac():
    for host in ("localhost", "::1", ""):
        assert invite(Address(host, 8800), wifi)["lan"] is None, host


def test_listening_on_every_interface_offers_the_wifi_address():
    assert invite(Address("0.0.0.0", 8801), wifi)["lan"] == "http://192.168.1.23:8801"


def test_listening_on_one_address_offers_that_address():
    assert invite(Address("10.0.0.5", 8800), wifi)["lan"] == "http://10.0.0.5:8800"


def test_no_network_means_no_wifi_address():
    assert invite(Address("0.0.0.0", 8800), no_network)["lan"] is None


def test_the_hub_address_is_the_public_url_and_the_hub_has_no_second_window():
    shown = invite(Address("127.0.0.1", 8800, public_url="https://dnd.example.cc", hub=True), wifi)
    assert shown == {"url": "https://dnd.example.cc", "lan": None, "here": None}


def test_listening_on_one_wifi_address_offers_no_second_window():
    """guest.localhost goes to 127.0.0.1, where a server bound to 10.0.0.5 does not listen."""
    assert invite(Address("10.0.0.5", 8800), wifi)["here"] is None


def test_every_interface_and_loopback_still_offer_the_second_window():
    for host in ("0.0.0.0", "::", "127.0.0.1", "localhost", "::1", ""):
        assert invite(Address(host, 8800), wifi)["here"] == "http://guest.localhost:8800", host
